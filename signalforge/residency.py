"""signalforge.residency — Fail-Closed Multi-Region Data Sovereignty & Cross-Border Residency Router (GDPR Art. 44 / HIPAA)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from signalforge.evidence import build_branded_pdf

SOVEREIGN_REGIONS = ("us-east-1", "us-west-2", "eu-central-1", "eu-west-1", "uk-london-1", "ca-central-1", "ap-tokyo-1")


class DataResidencyRouter:
    """SQLite WAL-backed data sovereignty router enforcing regional write/export boundaries and PDF 1.4 certificates."""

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
                CREATE TABLE IF NOT EXISTS sf_residency_policies (
                    tenant_id TEXT PRIMARY KEY,
                    primary_region TEXT NOT NULL,
                    allowed_regions_json TEXT NOT NULL,
                    cross_border_export_allowed INTEGER NOT NULL DEFAULT 0,
                    framework TEXT NOT NULL DEFAULT 'HIPAA',
                    updated_by TEXT NOT NULL DEFAULT 'ciso',
                    policy_sha256 TEXT NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_residency_transfers (
                    transfer_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    target_region TEXT NOT NULL,
                    allowed INTEGER NOT NULL,
                    deny_reason TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'api',
                    transfer_sha256 TEXT NOT NULL,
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

    def assign_tenant_region(
        self,
        tenant_id: str,
        primary_region: str,
        allowed_regions: Optional[List[str]] = None,
        cross_border_export_allowed: bool = False,
        framework: str = "HIPAA",
        actor: str = "ciso",
    ) -> Dict[str, Any]:
        tid = tenant_id.strip()
        reg = primary_region.strip().lower()
        if not tid:
            raise ValueError("tenant_id_required")
        if reg not in SOVEREIGN_REGIONS:
            raise ValueError(f"unsupported_sovereign_region: {primary_region}")
        allowed = sorted({reg, *(r.strip().lower() for r in (allowed_regions or []) if r and r.strip())})
        for r in allowed:
            if r not in SOVEREIGN_REGIONS:
                raise ValueError(f"unsupported_sovereign_region: {r}")

        now = time.time()
        policy_body = {
            "tenant_id": tid,
            "primary_region": reg,
            "allowed_regions": allowed,
            "cross_border_export_allowed": bool(cross_border_export_allowed),
            "framework": framework.strip(),
            "updated_by": actor.strip(),
        }
        p_sha = hashlib.sha256(json.dumps(policy_body, sort_keys=True).encode("utf-8")).hexdigest()

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_residency_policies (
                    tenant_id, primary_region, allowed_regions_json, cross_border_export_allowed,
                    framework, updated_by, policy_sha256, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(tenant_id) DO UPDATE SET
                    primary_region = excluded.primary_region,
                    allowed_regions_json = excluded.allowed_regions_json,
                    cross_border_export_allowed = excluded.cross_border_export_allowed,
                    framework = excluded.framework,
                    updated_by = excluded.updated_by,
                    policy_sha256 = excluded.policy_sha256,
                    updated_at = excluded.updated_at
                """,
                (tid, reg, json.dumps(allowed), 1 if cross_border_export_allowed else 0, framework.strip(), actor.strip(), p_sha, now),
            )
            self._conn.commit()
        return {"ok": True, **policy_body, "policy_sha256": p_sha, "updated_at": now}

    def validate_operation(
        self,
        tenant_id: str,
        target_region: str,
        operation: str = "write",
        actor: str = "api",
    ) -> Dict[str, Any]:
        """Enforce fail-closed regional sovereignty for write/store/backup/export operations."""
        tid = tenant_id.strip()
        treg = target_region.strip().lower()
        op = operation.strip().lower()
        now = time.time()

        with self._lock:
            pol = self._conn.execute("SELECT * FROM sf_residency_policies WHERE tenant_id = ?", (tid,)).fetchone()
            allowed = False
            deny_reason = ""
            primary = ""
            if pol is None:
                deny_reason = "tenant_residency_policy_missing"
            else:
                primary = str(pol["primary_region"])
                allowed_set = set(json.loads(pol["allowed_regions_json"]))
                cross_ok = bool(pol["cross_border_export_allowed"])
                if op == "export":
                    if treg in allowed_set or cross_ok:
                        allowed = True
                    else:
                        deny_reason = "cross_border_export_prohibited"
                else:
                    if treg in allowed_set:
                        allowed = True
                    else:
                        deny_reason = "residency_violation_unauthorized_region"

            xfer_id = f"res_{uuid.uuid4().hex[:12]}"
            x_sha = hashlib.sha256(f"{xfer_id}|{tid}|{op}|{treg}|{allowed}|{deny_reason}|{now}".encode("utf-8")).hexdigest()
            self._conn.execute(
                """
                INSERT INTO sf_residency_transfers (
                    transfer_id, tenant_id, operation, target_region, allowed, deny_reason, actor, transfer_sha256, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (xfer_id, tid, op, treg, 1 if allowed else 0, deny_reason, actor.strip(), x_sha, now),
            )
            self._conn.commit()

        return {
            "ok": True,
            "transfer_id": xfer_id,
            "tenant_id": tid,
            "primary_region": primary,
            "target_region": treg,
            "operation": op,
            "allowed": allowed,
            "deny_reason": deny_reason,
            "transfer_sha256": x_sha,
        }

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            pols = self._conn.execute("SELECT * FROM sf_residency_policies ORDER BY tenant_id ASC").fetchall()
            stats = self._conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COALESCE(SUM(CASE WHEN allowed = 1 THEN 1 ELSE 0 END), 0) AS allowed_cnt,
                    COALESCE(SUM(CASE WHEN allowed = 0 THEN 1 ELSE 0 END), 0) AS blocked_cnt
                FROM sf_residency_transfers
                """
            ).fetchone()
        return {
            "ok": True,
            "schema": "signalforge.residency_summary.v1",
            "supported_regions": list(SOVEREIGN_REGIONS),
            "pinned_tenants": len(pols),
            "total_checks": int(stats["total"]),
            "allowed_checks": int(stats["allowed_cnt"]),
            "blocked_violations": int(stats["blocked_cnt"]),
            "policies": [
                {
                    "tenant_id": r["tenant_id"],
                    "primary_region": r["primary_region"],
                    "allowed_regions": json.loads(r["allowed_regions_json"]),
                    "cross_border_export_allowed": bool(r["cross_border_export_allowed"]),
                    "framework": r["framework"],
                    "policy_sha256": r["policy_sha256"],
                }
                for r in pols
            ],
        }

    def export_sovereignty_certificate_pdf(self, tenant_id: str, issuer_name: str = "SignalForge Data Sovereignty") -> bytes:
        tid = tenant_id.strip()
        with self._lock:
            pol = self._conn.execute("SELECT * FROM sf_residency_policies WHERE tenant_id = ?", (tid,)).fetchone()
            if pol is None:
                raise KeyError(f"tenant_residency_policy_not_found: {tid}")
            xfers = self._conn.execute(
                "SELECT operation, target_region, allowed, deny_reason FROM sf_residency_transfers WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 8",
                (tid,),
            ).fetchall()
        allowed_list = json.loads(pol["allowed_regions_json"])
        kpi_rows = [
            ("Tenant ID", tid),
            ("Primary Sovereign Region", str(pol["primary_region"])),
            ("Allowed Regions", ", ".join(allowed_list)),
            ("Compliance Framework", str(pol["framework"])),
            ("Cross-Border Export", "ALLOWED" if bool(pol["cross_border_export_allowed"]) else "PROHIBITED (Fail-Closed)"),
        ]
        findings = [
            f"[{'ALLOW' if bool(x['allowed']) else 'BLOCK'}] {x['operation']} -> {x['target_region']} ({x['deny_reason'] or 'sovereign_ok'})"
            for x in xfers
        ] or ["No cross-region operations recorded yet; policy pinned and active."]
        return build_branded_pdf(
            title=f"{issuer_name} — Residency Certificate",
            subtitle=f"Tenant {tid} · {pol['primary_region']} ({pol['framework']})",
            verdict=f"PINNED: {str(pol['primary_region']).upper()}",
            receipt_sha256=str(pol["policy_sha256"]),
            kpi_rows=kpi_rows,
            findings=findings,
            charter_note="Fail-closed data residency certificate supporting GDPR Art. 44 / HIPAA DPA compliance.",
        )
