"""signalforge.agent_guard — AI Agent Governance Gateway: Tool Allowlists, Budget Caps & Deterministic PII/PHI Scrubbing."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SENSITIVE_KEYS = {"ssn", "dob", "mrn", "patient_name", "password", "secret", "api_key", "token", "credit_card"}
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")


def scrub_pii_value(val: Any) -> Tuple[Any, int]:
    """Recursively redact PII/PHI patterns and sensitive dictionary keys; returns (scrubbed_value, redaction_count)."""
    if isinstance(val, dict):
        out: Dict[str, Any] = {}
        count = 0
        for k, v in val.items():
            if str(k).strip().lower() in _SENSITIVE_KEYS:
                out[k] = "[REDACTED]"
                count += 1
            else:
                sv, c = scrub_pii_value(v)
                out[k] = sv
                count += c
        return out, count
    if isinstance(val, list):
        out_l: List[Any] = []
        count = 0
        for item in val:
            sv, c = scrub_pii_value(item)
            out_l.append(sv)
            count += c
        return out_l, count
    if isinstance(val, str):
        count = 0
        s = val
        for rx, tag in ((_SSN_RE, "[REDACTED_SSN]"), (_EMAIL_RE, "[REDACTED_EMAIL]"), (_PHONE_RE, "[REDACTED_PHONE]")):
            s, n = rx.subn(tag, s)
            count += n
        return s, count
    return val, 0


class AgentPolicyGuard:
    """SQLite WAL-backed governance gateway enforcing tool permissions, rolling budget/call caps, and PII scrubbing."""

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
                CREATE TABLE IF NOT EXISTS sf_agent_policies (
                    agent_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    allowed_tools_json TEXT NOT NULL DEFAULT '["*"]',
                    denied_tools_json TEXT NOT NULL DEFAULT '[]',
                    max_calls_per_window INTEGER NOT NULL DEFAULT 100,
                    window_seconds INTEGER NOT NULL DEFAULT 3600,
                    max_cost_cents_per_window INTEGER NOT NULL DEFAULT 5000,
                    require_pii_scrub INTEGER NOT NULL DEFAULT 1,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_agent_invocations (
                    invocation_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    allowed INTEGER NOT NULL,
                    deny_reason TEXT NOT NULL DEFAULT '',
                    cost_cents INTEGER NOT NULL DEFAULT 0,
                    pii_redactions INTEGER NOT NULL DEFAULT 0,
                    scrubbed_args_json TEXT NOT NULL DEFAULT '{}',
                    invocation_sha256 TEXT NOT NULL,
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

    def set_policy(
        self,
        agent_id: str,
        tenant_id: str = "default_tenant",
        allowed_tools: Optional[List[str]] = None,
        denied_tools: Optional[List[str]] = None,
        max_calls_per_window: int = 100,
        window_seconds: int = 3600,
        max_cost_cents_per_window: int = 5000,
        require_pii_scrub: bool = True,
    ) -> Dict[str, Any]:
        aid = agent_id.strip()
        if not aid:
            raise ValueError("agent_id_required")
        allow_l = sorted({t.strip() for t in (allowed_tools if allowed_tools is not None else ["*"]) if t and t.strip()})
        deny_l = sorted({t.strip() for t in (denied_tools or []) if t and t.strip()})
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_agent_policies (
                    agent_id, tenant_id, allowed_tools_json, denied_tools_json,
                    max_calls_per_window, window_seconds, max_cost_cents_per_window, require_pii_scrub, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(agent_id) DO UPDATE SET
                    tenant_id = excluded.tenant_id,
                    allowed_tools_json = excluded.allowed_tools_json,
                    denied_tools_json = excluded.denied_tools_json,
                    max_calls_per_window = excluded.max_calls_per_window,
                    window_seconds = excluded.window_seconds,
                    max_cost_cents_per_window = excluded.max_cost_cents_per_window,
                    require_pii_scrub = excluded.require_pii_scrub,
                    updated_at = excluded.updated_at
                """,
                (
                    aid,
                    tenant_id.strip(),
                    json.dumps(allow_l),
                    json.dumps(deny_l),
                    int(max_calls_per_window),
                    int(window_seconds),
                    int(max_cost_cents_per_window),
                    1 if require_pii_scrub else 0,
                    now,
                ),
            )
            self._conn.commit()
        return {
            "ok": True,
            "agent_id": aid,
            "tenant_id": tenant_id.strip(),
            "allowed_tools": allow_l,
            "denied_tools": deny_l,
            "max_calls_per_window": int(max_calls_per_window),
            "window_seconds": int(window_seconds),
            "max_cost_cents_per_window": int(max_cost_cents_per_window),
            "require_pii_scrub": bool(require_pii_scrub),
        }

    def authorize_and_record(
        self,
        agent_id: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        estimated_cost_cents: int = 10,
    ) -> Dict[str, Any]:
        """Evaluate agent policy, scrub PII/PHI, enforce call/cost budgets, and record immutable receipt."""
        aid = agent_id.strip()
        tool = tool_name.strip()
        now = time.time()
        raw_args = arguments or {}

        with self._lock:
            pol = self._conn.execute("SELECT * FROM sf_agent_policies WHERE agent_id = ?", (aid,)).fetchone()
            if pol is None:
                tenant_id = "unregistered_agent"
                allow_set = {"*"}
                deny_set: set[str] = set()
                max_calls = 100
                win_sec = 3600
                max_cost = 5000
                scrub_on = True
            else:
                tenant_id = str(pol["tenant_id"])
                allow_set = set(json.loads(pol["allowed_tools_json"]))
                deny_set = set(json.loads(pol["denied_tools_json"]))
                max_calls = int(pol["max_calls_per_window"])
                win_sec = int(pol["window_seconds"])
                max_cost = int(pol["max_cost_cents_per_window"])
                scrub_on = bool(pol["require_pii_scrub"])

            scrubbed_args, redactions = scrub_pii_value(raw_args) if scrub_on else (raw_args, 0)
            since = now - float(win_sec)
            usage = self._conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(cost_cents), 0) AS spent FROM sf_agent_invocations WHERE agent_id = ? AND allowed = 1 AND created_at >= ?",
                (aid, since),
            ).fetchone()
            calls_used = int(usage["cnt"])
            spent_cents = int(usage["spent"])

            allowed = True
            deny_reason = ""
            if tool in deny_set:
                allowed = False
                deny_reason = "policy_denied_tool"
            elif "*" not in allow_set and tool not in allow_set:
                allowed = False
                deny_reason = "tool_not_in_allowlist"
            elif calls_used >= max_calls:
                allowed = False
                deny_reason = "agent_call_quota_exceeded"
            elif spent_cents + int(estimated_cost_cents) > max_cost:
                allowed = False
                deny_reason = "agent_budget_exceeded"

            inv_id = f"inv_{uuid.uuid4().hex[:12]}"
            scrubbed_json = json.dumps(scrubbed_args, sort_keys=True, separators=(",", ":"))
            inv_sha = hashlib.sha256(
                f"{inv_id}|{aid}|{tenant_id}|{tool}|{allowed}|{deny_reason}|{estimated_cost_cents}|{scrubbed_json}".encode("utf-8")
            ).hexdigest()
            self._conn.execute(
                """
                INSERT INTO sf_agent_invocations (
                    invocation_id, agent_id, tenant_id, tool_name, allowed, deny_reason,
                    cost_cents, pii_redactions, scrubbed_args_json, invocation_sha256, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (inv_id, aid, tenant_id, tool, 1 if allowed else 0, deny_reason, int(estimated_cost_cents) if allowed else 0, int(redactions), scrubbed_json, inv_sha, now),
            )
            self._conn.commit()

        return {
            "ok": True,
            "invocation_id": inv_id,
            "agent_id": aid,
            "tenant_id": tenant_id,
            "tool_name": tool,
            "allowed": allowed,
            "deny_reason": deny_reason,
            "cost_cents": int(estimated_cost_cents) if allowed else 0,
            "pii_redactions": int(redactions),
            "scrubbed_arguments": scrubbed_args,
            "invocation_sha256": inv_sha,
        }

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            pol_rows = self._conn.execute("SELECT * FROM sf_agent_policies ORDER BY agent_id ASC").fetchall()
            inv_stats = self._conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COALESCE(SUM(CASE WHEN allowed = 1 THEN 1 ELSE 0 END), 0) AS allowed_cnt,
                    COALESCE(SUM(CASE WHEN allowed = 0 THEN 1 ELSE 0 END), 0) AS blocked_cnt,
                    COALESCE(SUM(cost_cents), 0) AS total_cost_cents,
                    COALESCE(SUM(pii_redactions), 0) AS total_pii_redactions
                FROM sf_agent_invocations
                """
            ).fetchone()
        return {
            "ok": True,
            "schema": "signalforge.agent_governance_summary.v1",
            "policies_count": len(pol_rows),
            "total_invocations": int(inv_stats["total"]),
            "allowed_invocations": int(inv_stats["allowed_cnt"]),
            "blocked_invocations": int(inv_stats["blocked_cnt"]),
            "total_cost_cents": int(inv_stats["total_cost_cents"]),
            "total_pii_redactions": int(inv_stats["total_pii_redactions"]),
            "policies": [
                {
                    "agent_id": r["agent_id"],
                    "tenant_id": r["tenant_id"],
                    "allowed_tools": json.loads(r["allowed_tools_json"]),
                    "denied_tools": json.loads(r["denied_tools_json"]),
                    "max_calls_per_window": int(r["max_calls_per_window"]),
                    "max_cost_cents_per_window": int(r["max_cost_cents_per_window"]),
                    "require_pii_scrub": bool(r["require_pii_scrub"]),
                }
                for r in pol_rows
            ],
        }
