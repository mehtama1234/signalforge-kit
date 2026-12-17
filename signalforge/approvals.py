"""signalforge.approvals — Four-Eyes Dual-Control Approval Gates & Cryptographic Change Certificates (SOC 2 CC8.1 / 21 CFR Part 11)."""
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from signalforge.evidence import build_branded_pdf


class ApprovalGateStore:
    """SQLite WAL-backed dual-control (four-eyes) approval engine forbidding self-approval and minting SHA-256 certificates."""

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
                CREATE TABLE IF NOT EXISTS sf_approval_requests (
                    request_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    target_resource TEXT NOT NULL,
                    requester TEXT NOT NULL,
                    rationale TEXT NOT NULL DEFAULT '',
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    request_sha256 TEXT NOT NULL,
                    required_approvers INTEGER NOT NULL DEFAULT 2,
                    status TEXT NOT NULL DEFAULT 'pending',
                    certificate_sha256 TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_approval_votes (
                    vote_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL DEFAULT 'default',
                    approver TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'reviewer',
                    decision TEXT NOT NULL,
                    comment TEXT NOT NULL DEFAULT '',
                    vote_sha256 TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    UNIQUE(request_id, approver)
                );
                """
            )
            try:
                self._conn.execute("ALTER TABLE sf_approval_votes ADD COLUMN tenant_id TEXT NOT NULL DEFAULT 'default'")
            except sqlite3.OperationalError:
                pass
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def request_approval(
        self,
        tenant_id: str,
        action_type: str,
        target_resource: str,
        requester: str,
        payload: Dict[str, Any] | None = None,
        required_approvers: int = 2,
        rationale: str = "",
    ) -> Dict[str, Any]:
        req_user = requester.strip().lower()
        if not req_user:
            raise ValueError("requester_required")
        req_count = max(1, int(required_approvers))
        now = time.time()
        req_id = f"apr_{uuid.uuid4().hex[:12]}"
        p_json = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"))
        req_sha = hashlib.sha256(
            f"{tenant_id.strip()}|{action_type.strip()}|{target_resource.strip()}|{req_user}|{p_json}".encode("utf-8")
        ).hexdigest()

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_approval_requests (
                    request_id, tenant_id, action_type, target_resource, requester, rationale,
                    payload_json, request_sha256, required_approvers, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (req_id, tenant_id.strip(), action_type.strip(), target_resource.strip(), req_user, rationale.strip(), p_json, req_sha, req_count, now, now),
            )
            self._conn.commit()
        return self.get_request(req_id, tenant_id=tenant_id.strip())

    def _compute_certificate_sha(self, request_sha: str, votes: List[Dict[str, Any]]) -> str:
        approved_votes = [
            {"approver": v["approver"], "role": v["role"], "vote_sha256": v["vote_sha256"]}
            for v in votes
            if v["decision"] == "approve"
        ]
        body = json.dumps({"request_sha256": request_sha, "approvals": approved_votes}, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def cast_vote(
        self,
        request_id: str,
        approver: str,
        decision: str = "approve",
        role: str = "qa_director",
        comment: str = "",
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        req_id = request_id.strip()
        app_user = approver.strip().lower()
        dec = decision.strip().lower()
        if dec not in ("approve", "reject"):
            raise ValueError(f"invalid_decision: {decision}")

        now = time.time()
        with self._lock:
            if tenant_id is not None:
                row = self._conn.execute(
                    "SELECT * FROM sf_approval_requests WHERE request_id = ? AND tenant_id = ?",
                    (req_id, tenant_id.strip()),
                ).fetchone()
            else:
                row = self._conn.execute("SELECT * FROM sf_approval_requests WHERE request_id = ?", (req_id,)).fetchone()
            if row is None:
                raise KeyError(f"approval_request_not_found: {req_id}")
            if row["status"] != "pending":
                raise ValueError(f"approval_request_already_{row['status']}")
            if app_user == str(row["requester"]).strip().lower():
                raise PermissionError("self_approval_forbidden")

            existing = self._conn.execute(
                "SELECT vote_id FROM sf_approval_votes WHERE request_id = ? AND approver = ?",
                (req_id, app_user),
            ).fetchone()
            if existing is not None:
                raise ValueError("duplicate_approver_vote")

            vote_id = f"vot_{uuid.uuid4().hex[:12]}"
            vote_sha = hashlib.sha256(f"{req_id}|{app_user}|{role.strip()}|{dec}|{comment.strip()}|{now}".encode("utf-8")).hexdigest()
            req_tid = str(row["tenant_id"])
            self._conn.execute(
                """
                INSERT INTO sf_approval_votes (vote_id, request_id, tenant_id, approver, role, decision, comment, vote_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (vote_id, req_id, req_tid, app_user, role.strip(), dec, comment.strip(), vote_sha, now),
            )

            votes = [
                dict(v)
                for v in self._conn.execute(
                    "SELECT * FROM sf_approval_votes WHERE request_id = ? ORDER BY created_at ASC, rowid ASC",
                    (req_id,),
                ).fetchall()
            ]
            new_status = "pending"
            cert_sha = ""
            if dec == "reject":
                new_status = "rejected"
            else:
                approvals_count = sum(1 for v in votes if v["decision"] == "approve")
                if approvals_count >= int(row["required_approvers"]):
                    new_status = "approved"
                    cert_sha = self._compute_certificate_sha(row["request_sha256"], votes)

            self._conn.execute(
                "UPDATE sf_approval_requests SET status = ?, certificate_sha256 = ?, updated_at = ? WHERE request_id = ?",
                (new_status, cert_sha, now, req_id),
            )
            self._conn.commit()
        return self.get_request(req_id, tenant_id=tenant_id)

    def get_request(self, request_id: str, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        req_id = request_id.strip()
        with self._lock:
            if tenant_id is not None:
                row = self._conn.execute(
                    "SELECT * FROM sf_approval_requests WHERE request_id = ? AND tenant_id = ?",
                    (req_id, tenant_id.strip()),
                ).fetchone()
            else:
                row = self._conn.execute("SELECT * FROM sf_approval_requests WHERE request_id = ?", (req_id,)).fetchone()
            if row is None:
                raise KeyError(f"approval_request_not_found: {req_id}")
            votes = [
                dict(v)
                for v in self._conn.execute(
                    "SELECT * FROM sf_approval_votes WHERE request_id = ? ORDER BY created_at ASC, rowid ASC",
                    (req_id,),
                ).fetchall()
            ]
        return {
            "ok": True,
            "schema": "signalforge.approval_request.v1",
            "request_id": row["request_id"],
            "tenant_id": row["tenant_id"],
            "action_type": row["action_type"],
            "target_resource": row["target_resource"],
            "requester": row["requester"],
            "rationale": row["rationale"],
            "payload": json.loads(row["payload_json"]),
            "request_sha256": row["request_sha256"],
            "required_approvers": int(row["required_approvers"]),
            "status": row["status"],
            "certificate_sha256": row["certificate_sha256"],
            "approvals_received": sum(1 for v in votes if v["decision"] == "approve"),
            "votes": votes,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def verify_certificate(self, request_id: str, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        req = self.get_request(request_id, tenant_id=tenant_id)
        if req["status"] != "approved" or not req["certificate_sha256"]:
            return {"ok": True, "request_id": req["request_id"], "certificate_valid": False, "reason": f"status_is_{req['status']}"}
        for v in req["votes"]:
            if v["approver"].strip().lower() == req["requester"].strip().lower():
                return {"ok": True, "request_id": req["request_id"], "certificate_valid": False, "reason": "self_approval_violation"}
        expected = self._compute_certificate_sha(req["request_sha256"], req["votes"])
        valid = hmac.compare_digest(expected, req["certificate_sha256"]) and req["approvals_received"] >= req["required_approvers"]
        return {
            "ok": True,
            "request_id": req["request_id"],
            "certificate_valid": valid,
            "certificate_sha256": req["certificate_sha256"],
            "approvals_received": req["approvals_received"],
            "required_approvers": req["required_approvers"],
        }

    def list_requests(self, limit: int = 50, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            if tenant_id is not None:
                rows = self._conn.execute(
                    "SELECT request_id, tenant_id, action_type, target_resource, requester, required_approvers, status, certificate_sha256, created_at FROM sf_approval_requests WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ?",
                    (tenant_id.strip(), int(limit)),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT request_id, tenant_id, action_type, target_resource, requester, required_approvers, status, certificate_sha256, created_at FROM sf_approval_requests ORDER BY created_at DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
        items = [dict(r) for r in rows]
        return {
            "ok": True,
            "schema": "signalforge.approval_queue.v1",
            "total": len(items),
            "pending": sum(1 for i in items if i["status"] == "pending"),
            "approved": sum(1 for i in items if i["status"] == "approved"),
            "rejected": sum(1 for i in items if i["status"] == "rejected"),
            "requests": items,
        }

    def export_approval_pdf(
        self,
        request_id: str,
        issuer_name: str = "SignalForge Change Governance",
        tenant_id: Optional[str] = None,
    ) -> bytes:
        req = self.get_request(request_id, tenant_id=tenant_id)
        kpi_rows = [
            ("Request ID", str(req["request_id"])),
            ("Action / Resource", f"{req['action_type']} -> {req['target_resource']}"),
            ("Tenant / Requester", f"{req['tenant_id']} / {req['requester']}"),
            ("Quorum", f"{req['approvals_received']} / {req['required_approvers']} distinct approvers"),
            ("Status", str(req["status"]).upper()),
        ]
        findings = [f"Rationale: {req['rationale'] or 'n/a'}"]
        for v in req["votes"]:
            findings.append(f"[Vote:{v['decision'].upper()}] {v['approver']} ({v['role']}): {v['comment']}")
        return build_branded_pdf(
            title=f"{issuer_name} — Dual-Control Approval Certificate",
            subtitle=f"{req['action_type']} on {req['target_resource']} ({req['request_id']})",
            verdict=f"STATUS: {str(req['status']).upper()}",
            receipt_sha256=str(req["certificate_sha256"] or req["request_sha256"]),
            kpi_rows=kpi_rows,
            findings=findings,
            charter_note="Four-eyes dual-control change certificate enforcing non-self-approval (SOC 2 CC8.1 / 21 CFR Part 11).",
        )
