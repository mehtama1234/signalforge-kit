"""signalforge.flags — Deterministic Feature Flags, Canary Rollouts & Emergency Kill-Switch Engine (SOC 2 CC8.1)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


def _cohort_bucket(flag_key: str, tenant_id: str) -> int:
    digest = hashlib.sha256(f"{flag_key.strip()}:{tenant_id.strip()}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


class FeatureFlagStore:
    """SQLite WAL-backed deterministic feature flag store with fail-closed kill switches and change audit log."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sf_feature_flags (
                    flag_key TEXT PRIMARY KEY,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    rollout_pct INTEGER NOT NULL DEFAULT 100,
                    allow_tenants_json TEXT NOT NULL DEFAULT '[]',
                    deny_tenants_json TEXT NOT NULL DEFAULT '[]',
                    kill_switch INTEGER NOT NULL DEFAULT 0,
                    description TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT 'ops',
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_flag_audit (
                    audit_id TEXT PRIMARY KEY,
                    flag_key TEXT NOT NULL,
                    action TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    state_json TEXT NOT NULL,
                    change_sha256 TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def set_flag(
        self,
        flag_key: str,
        enabled: bool = True,
        rollout_pct: int = 100,
        allow_tenants: Optional[List[str]] = None,
        deny_tenants: Optional[List[str]] = None,
        kill_switch: bool = False,
        description: str = "",
        actor: str = "ops",
        reason: str = "flag_update",
    ) -> Dict[str, Any]:
        key = flag_key.strip()
        if not key:
            raise ValueError("flag_key_required")
        pct = max(0, min(100, int(rollout_pct)))
        allow_list = sorted({t.strip() for t in (allow_tenants or []) if t and t.strip()})
        deny_list = sorted({t.strip() for t in (deny_tenants or []) if t and t.strip()})
        now = time.time()

        state = {
            "flag_key": key,
            "enabled": bool(enabled),
            "rollout_pct": pct,
            "allow_tenants": allow_list,
            "deny_tenants": deny_list,
            "kill_switch": bool(kill_switch),
            "description": description.strip(),
            "updated_by": actor.strip(),
            "updated_at": now,
        }
        state_json = json.dumps(state, sort_keys=True)
        change_sha = hashlib.sha256(f"{key}|{actor}|{reason}|{state_json}".encode("utf-8")).hexdigest()
        audit_id = f"flg_{uuid.uuid4().hex[:12]}"

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_feature_flags (
                    flag_key, enabled, rollout_pct, allow_tenants_json, deny_tenants_json,
                    kill_switch, description, updated_by, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(flag_key) DO UPDATE SET
                    enabled = excluded.enabled,
                    rollout_pct = excluded.rollout_pct,
                    allow_tenants_json = excluded.allow_tenants_json,
                    deny_tenants_json = excluded.deny_tenants_json,
                    kill_switch = excluded.kill_switch,
                    description = excluded.description,
                    updated_by = excluded.updated_by,
                    updated_at = excluded.updated_at
                """,
                (key, 1 if enabled else 0, pct, json.dumps(allow_list), json.dumps(deny_list), 1 if kill_switch else 0, description.strip(), actor.strip(), now),
            )
            self._conn.execute(
                """
                INSERT INTO sf_flag_audit (audit_id, flag_key, action, actor, reason, state_json, change_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (audit_id, key, "kill_switch" if kill_switch else "set_flag", actor.strip(), reason.strip(), state_json, change_sha, now),
            )
            self._conn.commit()
        return {"ok": True, "audit_id": audit_id, "change_sha256": change_sha, **state}

    def trip_kill_switch(self, flag_key: str, actor: str = "incident_commander", reason: str = "Emergency kill switch tripped") -> Dict[str, Any]:
        """Fail-closed emergency kill-switch overriding all allowlists and rollout percentages."""
        key = flag_key.strip()
        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_feature_flags WHERE flag_key = ?", (key,)).fetchone()
        if row is None:
            return self.set_flag(key, enabled=False, rollout_pct=0, kill_switch=True, actor=actor, reason=reason)
        return self.set_flag(
            key,
            enabled=bool(row["enabled"]),
            rollout_pct=int(row["rollout_pct"]),
            allow_tenants=json.loads(row["allow_tenants_json"]),
            deny_tenants=json.loads(row["deny_tenants_json"]),
            kill_switch=True,
            description=str(row["description"]),
            actor=actor,
            reason=reason,
        )

    def evaluate(self, flag_key: str, tenant_id: str) -> Dict[str, Any]:
        """Deterministically evaluate a flag for a tenant (fail-closed on unknown flag or active kill-switch)."""
        key = flag_key.strip()
        tid = tenant_id.strip()
        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_feature_flags WHERE flag_key = ?", (key,)).fetchone()
        if row is None:
            return {"flag_key": key, "tenant_id": tid, "active": False, "reason": "flag_not_found", "bucket": _cohort_bucket(key, tid)}

        bucket = _cohort_bucket(key, tid)
        if bool(row["kill_switch"]):
            return {"flag_key": key, "tenant_id": tid, "active": False, "reason": "kill_switch_active", "bucket": bucket}

        deny_set = set(json.loads(row["deny_tenants_json"]))
        if tid in deny_set:
            return {"flag_key": key, "tenant_id": tid, "active": False, "reason": "tenant_denied", "bucket": bucket}

        if not bool(row["enabled"]):
            return {"flag_key": key, "tenant_id": tid, "active": False, "reason": "flag_disabled", "bucket": bucket}

        allow_set = set(json.loads(row["allow_tenants_json"]))
        if tid in allow_set:
            return {"flag_key": key, "tenant_id": tid, "active": True, "reason": "tenant_allowlisted", "bucket": bucket}

        pct = int(row["rollout_pct"])
        active = bucket < pct
        return {
            "flag_key": key,
            "tenant_id": tid,
            "active": active,
            "reason": "cohort_in_rollout" if active else "cohort_outside_rollout",
            "bucket": bucket,
            "rollout_pct": pct,
        }

    def list_flags(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM sf_feature_flags ORDER BY flag_key ASC").fetchall()
        return [
            {
                "flag_key": r["flag_key"],
                "enabled": bool(r["enabled"]),
                "rollout_pct": int(r["rollout_pct"]),
                "allow_tenants": json.loads(r["allow_tenants_json"]),
                "deny_tenants": json.loads(r["deny_tenants_json"]),
                "kill_switch": bool(r["kill_switch"]),
                "description": r["description"],
                "updated_by": r["updated_by"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def evaluate_all(self, tenant_id: str) -> Dict[str, Any]:
        flags = self.list_flags()
        evaluated = {f["flag_key"]: self.evaluate(f["flag_key"], tenant_id) for f in flags}
        digest = hashlib.sha256(json.dumps({"tenant_id": tenant_id, "flags": evaluated}, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "schema": "signalforge.flag_evaluation.v1",
            "tenant_id": tenant_id,
            "flags": evaluated,
            "evaluation_sha256": digest,
        }

    def audit_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT audit_id, flag_key, action, actor, reason, change_sha256, created_at FROM sf_flag_audit ORDER BY created_at DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [dict(r) for r in rows]
