"""signalforge.keys — Zero-Downtime Multi-Key JWT & Webhook Signing Ring (SOC 2 CC6.1 / CC6.2)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + pad)


class KeyRing:
    """SQLite-backed multi-key signing ring supporting zero-downtime key rotation and instant revocation."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        self.ensure_active_key("jwt")
        self.ensure_active_key("webhook")

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sf_signing_keys (
                    kid TEXT PRIMARY KEY,
                    purpose TEXT NOT NULL,
                    secret TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    rotated_at REAL,
                    revoked_at REAL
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

    def ensure_active_key(self, purpose: str = "jwt") -> Dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT kid, purpose, status, created_at FROM sf_signing_keys WHERE purpose = ? AND status = 'active' ORDER BY created_at DESC LIMIT 1",
                (purpose,),
            ).fetchone()
            if row is not None:
                return dict(row)
            kid = f"sfk_{purpose}_{secrets.token_hex(6)}"
            sec = secrets.token_urlsafe(48)
            now = time.time()
            self._conn.execute(
                "INSERT INTO sf_signing_keys (kid, purpose, secret, status, created_at) VALUES (?, ?, ?, 'active', ?)",
                (kid, purpose, sec, now),
            )
            self._conn.commit()
            return {"kid": kid, "purpose": purpose, "status": "active", "created_at": now}

    def rotate_key(self, purpose: str = "jwt") -> Dict[str, Any]:
        """Promote a brand-new active key while moving prior active keys to zero-downtime 'grace' verification."""
        now = time.time()
        new_kid = f"sfk_{purpose}_{secrets.token_hex(6)}"
        new_sec = secrets.token_urlsafe(48)
        with self._lock:
            prev_rows = self._conn.execute(
                "SELECT kid FROM sf_signing_keys WHERE purpose = ? AND status = 'active'",
                (purpose,),
            ).fetchall()
            prev_kids = [r["kid"] for r in prev_rows]
            self._conn.execute(
                "UPDATE sf_signing_keys SET status = 'grace', rotated_at = ? WHERE purpose = ? AND status = 'active'",
                (now, purpose),
            )
            self._conn.execute(
                "INSERT INTO sf_signing_keys (kid, purpose, secret, status, created_at) VALUES (?, ?, ?, 'active', ?)",
                (new_kid, purpose, new_sec, now),
            )
            self._conn.commit()
        return {
            "ok": True,
            "purpose": purpose,
            "new_active_kid": new_kid,
            "grace_kids": prev_kids,
            "rotated_at": now,
        }

    def revoke_key(self, kid: str) -> Dict[str, Any]:
        """Immediately revoke a signing key so all tokens/webhooks bearing this kid fail closed."""
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE sf_signing_keys SET status = 'revoked', revoked_at = ? WHERE kid = ?",
                (now, kid),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"signing_key_not_found: {kid}")
        return {"ok": True, "kid": kid, "status": "revoked", "revoked_at": now}

    def _get_active_secret(self, purpose: str) -> tuple[str, str]:
        self.ensure_active_key(purpose)
        with self._lock:
            row = self._conn.execute(
                "SELECT kid, secret FROM sf_signing_keys WHERE purpose = ? AND status = 'active' ORDER BY created_at DESC LIMIT 1",
                (purpose,),
            ).fetchone()
        if row is None:
            raise RuntimeError(f"no_active_key_for_{purpose}")
        return str(row["kid"]), str(row["secret"])

    def _get_verifiable_secret(self, kid: str, purpose: str) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT secret, status FROM sf_signing_keys WHERE kid = ? AND purpose = ?",
                (kid, purpose),
            ).fetchone()
        if row is None or row["status"] not in ("active", "grace"):
            return None
        return str(row["secret"])

    def sign_jwt(self, claims: Dict[str, Any], ttl_seconds: int = 86400) -> str:
        kid, secret = self._get_active_secret("jwt")
        now = int(time.time())
        header = {"alg": "HS256", "typ": "JWT", "kid": kid}
        payload = dict(claims)
        payload.setdefault("iat", now)
        payload.setdefault("exp", now + int(ttl_seconds))
        h_seg = _b64u_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        p_seg = _b64u_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        signing_input = f"{h_seg}.{p_seg}".encode("ascii")
        sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        return f"{h_seg}.{p_seg}.{_b64u_encode(sig)}"

    def verify_jwt(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            parts = token.strip().split(".")
            if len(parts) != 3:
                return None
            header = json.loads(_b64u_decode(parts[0]).decode("utf-8"))
            kid = str(header.get("kid") or "")
            if not kid:
                return None
            secret = self._get_verifiable_secret(kid, "jwt")
            if secret is None:
                return None
            signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
            expected = _b64u_encode(hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest())
            if not hmac.compare_digest(expected, parts[2]):
                return None
            payload = json.loads(_b64u_decode(parts[1]).decode("utf-8"))
            if int(payload.get("exp", 0)) < int(time.time()):
                return None
            payload["_verified_kid"] = kid
            return payload
        except Exception:
            return None

    def sign_webhook(self, payload_bytes: bytes, timestamp: Optional[int] = None) -> Dict[str, Any]:
        kid, secret = self._get_active_secret("webhook")
        ts = int(time.time()) if timestamp is None else int(timestamp)
        signed = f"{ts}.".encode("ascii") + payload_bytes
        digest = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
        return {
            "kid": kid,
            "timestamp": ts,
            "signature": f"t={ts},kid={kid},v1={digest}",
        }

    def verify_webhook(self, payload_bytes: bytes, sig_header: str, tolerance_seconds: int = 300) -> bool:
        try:
            kv: Dict[str, str] = {}
            for part in sig_header.split(","):
                if "=" in part:
                    k, v = part.strip().split("=", 1)
                    kv[k.strip()] = v.strip()
            ts = int(kv["t"])
            kid = kv["kid"]
            sig = kv["v1"]
            if abs(int(time.time()) - ts) > int(tolerance_seconds):
                return False
            secret = self._get_verifiable_secret(kid, "webhook")
            if secret is None:
                return False
            signed = f"{ts}.".encode("ascii") + payload_bytes
            expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, sig)
        except Exception:
            return False

    def public_jwks_metadata(self) -> Dict[str, Any]:
        """Return public non-secret key hygiene metadata suitable for /.well-known/signalforge-jwks.json."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT kid, purpose, status, created_at, rotated_at, revoked_at FROM sf_signing_keys ORDER BY created_at DESC"
            ).fetchall()
        keys: List[Dict[str, Any]] = [
            {
                "kid": r["kid"],
                "purpose": r["purpose"],
                "alg": "HS256",
                "status": r["status"],
                "created_at": r["created_at"],
                "rotated_at": r["rotated_at"],
                "revoked_at": r["revoked_at"],
            }
            for r in rows
        ]
        return {
            "schema": "signalforge.jwks_hygiene.v1",
            "total_keys": len(keys),
            "active_kids": {k["purpose"]: k["kid"] for k in keys if k["status"] == "active"},
            "grace_count": sum(1 for k in keys if k["status"] == "grace"),
            "revoked_count": sum(1 for k in keys if k["status"] == "revoked"),
            "keys": keys,
        }
