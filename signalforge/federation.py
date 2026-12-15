"""signalforge.federation — Zero-Trust Cross-Organization Cryptographic Evidence Exchange (OEM <-> Hospital <-> Auditor)."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class FederationLedger:
    """SQLite WAL-backed zero-trust peer registry and HMAC-SHA256 signed evidence envelope exchange."""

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
                CREATE TABLE IF NOT EXISTS sf_federation_peers (
                    peer_id TEXT PRIMARY KEY,
                    org_name TEXT NOT NULL,
                    shared_secret TEXT NOT NULL,
                    allowed_scopes_json TEXT NOT NULL DEFAULT '["compliance_receipt"]',
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at REAL NOT NULL,
                    revoked_at REAL
                );
                CREATE TABLE IF NOT EXISTS sf_federation_envelopes (
                    envelope_id TEXT PRIMARY KEY,
                    peer_id TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    signature_hex TEXT NOT NULL,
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

    def register_peer(
        self,
        peer_id: str,
        org_name: str,
        allowed_scopes: Optional[List[str]] = None,
        shared_secret: Optional[str] = None,
    ) -> Dict[str, Any]:
        pid = peer_id.strip()
        if not pid:
            raise ValueError("peer_id_required")
        scopes = sorted({s.strip() for s in (allowed_scopes or ["compliance_receipt", "sbom_attestation"]) if s and s.strip()})
        sec = (shared_secret or f"sf_fed_{secrets.token_urlsafe(32)}").strip()
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_federation_peers (peer_id, org_name, shared_secret, allowed_scopes_json, status, created_at)
                VALUES (?, ?, ?, ?, 'active', ?)
                ON CONFLICT(peer_id) DO UPDATE SET
                    org_name = excluded.org_name,
                    shared_secret = excluded.shared_secret,
                    allowed_scopes_json = excluded.allowed_scopes_json,
                    status = 'active',
                    revoked_at = NULL
                """,
                (pid, org_name.strip(), sec, json.dumps(scopes), now),
            )
            self._conn.commit()
        return {"ok": True, "peer_id": pid, "org_name": org_name.strip(), "allowed_scopes": scopes, "status": "active"}

    def revoke_peer(self, peer_id: str) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE sf_federation_peers SET status = 'revoked', revoked_at = ? WHERE peer_id = ?",
                (now, peer_id.strip()),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"federation_peer_not_found: {peer_id}")
        return {"ok": True, "peer_id": peer_id.strip(), "status": "revoked", "revoked_at": now}

    def issue_envelope(
        self,
        peer_id: str,
        origin_org: str,
        scope: str,
        artifact_sha256: str,
        metadata: Optional[Dict[str, Any]] = None,
        ttl_seconds: int = 3600,
    ) -> Dict[str, Any]:
        pid = peer_id.strip()
        sc = scope.strip()
        now = time.time()
        exp = now + float(ttl_seconds)

        with self._lock:
            peer = self._conn.execute("SELECT * FROM sf_federation_peers WHERE peer_id = ?", (pid,)).fetchone()
            if peer is None:
                raise KeyError(f"federation_peer_not_found: {pid}")
            if peer["status"] != "active":
                raise PermissionError("federation_peer_revoked")
            allowed_scopes = set(json.loads(peer["allowed_scopes_json"]))
            if sc not in allowed_scopes:
                raise PermissionError(f"federation_scope_not_allowed: {sc}")
            secret = str(peer["shared_secret"])

            env_id = f"fed_{uuid.uuid4().hex[:12]}"
            body = {
                "schema": "signalforge.federated_envelope.v1",
                "envelope_id": env_id,
                "peer_id": pid,
                "origin_org": origin_org.strip(),
                "scope": sc,
                "artifact_sha256": artifact_sha256.strip(),
                "metadata": metadata or {},
                "issued_at": round(now, 3),
                "expires_at": round(exp, 3),
            }
            canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig_hex = hmac.new(secret.encode("utf-8"), canonical, hashlib.sha256).hexdigest()

            self._conn.execute(
                """
                INSERT INTO sf_federation_envelopes (envelope_id, peer_id, scope, artifact_sha256, expires_at, signature_hex, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (env_id, pid, sc, artifact_sha256.strip(), exp, sig_hex, now),
            )
            self._conn.commit()
        return {"ok": True, "envelope": body, "signature_hmac_sha256": sig_hex}

    def verify_envelope(self, envelope: Dict[str, Any], signature_hmac_sha256: str, now_ts: Optional[float] = None) -> Dict[str, Any]:
        """Verify an incoming federated evidence envelope (fail-closed on tamper, expiry, revoked peer, or scope mismatch)."""
        now = time.time() if now_ts is None else float(now_ts)
        pid = str(envelope.get("peer_id") or "").strip()
        sc = str(envelope.get("scope") or "").strip()
        exp = float(envelope.get("expires_at") or 0.0)

        with self._lock:
            peer = self._conn.execute("SELECT * FROM sf_federation_peers WHERE peer_id = ?", (pid,)).fetchone()
        if peer is None:
            return {"ok": True, "verified": False, "reason": "unknown_federation_peer"}
        if peer["status"] != "active":
            return {"ok": True, "verified": False, "reason": "federation_peer_revoked"}
        if sc not in set(json.loads(peer["allowed_scopes_json"])):
            return {"ok": True, "verified": False, "reason": "federation_scope_not_allowed"}
        if now > exp:
            return {"ok": True, "verified": False, "reason": "federation_envelope_expired"}

        canonical = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected = hmac.new(str(peer["shared_secret"]).encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        valid = hmac.compare_digest(expected, signature_hmac_sha256.strip())
        return {
            "ok": True,
            "verified": valid,
            "reason": "verified" if valid else "hmac_signature_mismatch",
            "peer_id": pid,
            "org_name": peer["org_name"],
            "artifact_sha256": envelope.get("artifact_sha256"),
        }

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            peers = self._conn.execute(
                "SELECT peer_id, org_name, allowed_scopes_json, status, created_at FROM sf_federation_peers ORDER BY peer_id ASC"
            ).fetchall()
            env_cnt = int(self._conn.execute("SELECT COUNT(*) FROM sf_federation_envelopes").fetchone()[0])
        return {
            "ok": True,
            "schema": "signalforge.federation_summary.v1",
            "peers_count": len(peers),
            "active_peers": sum(1 for p in peers if p["status"] == "active"),
            "envelopes_issued": env_cnt,
            "peers": [
                {
                    "peer_id": p["peer_id"],
                    "org_name": p["org_name"],
                    "allowed_scopes": json.loads(p["allowed_scopes_json"]),
                    "status": p["status"],
                }
                for p in peers
            ],
        }
