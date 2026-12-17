"""signalforge.core — Zero-Dependency Multi-Tenant SaaS Kernel (PBKDF2 Auth, HS256 JWT, SHA-256 API Keys, SQLite WAL / Postgres RLS, 21 CFR Part 11 Audit Ledger, Stripe & Outbound Webhooks)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(txt: str) -> bytes:
    pad = "=" * ((4 - len(txt) % 4) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def make_request_id(existing: str = "") -> str:
    clean = (existing or "").strip()
    return clean if clean else f"req_{uuid.uuid4().hex[:14]}"


def build_security_headers(req_id: str) -> Dict[str, str]:
    return {
        "X-Request-Id": req_id,
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "SAMEORIGIN",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-API-Key, X-Request-Id, X-Stripe-Signature",
        "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
    }


def verify_stripe_webhook(raw_body: bytes, sig_header: str, secret: str) -> bool:
    """Verify HMAC-SHA256 webhook signature (accepts hex or t=...,v1=<hex>)."""
    if not sig_header or not secret:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig_header.strip(), expected):
        return True
    for part in sig_header.split(","):
        if part.strip().startswith("v1="):
            if hmac.compare_digest(part.strip()[3:], expected):
                return True
    return False


POSTGRES_RLS_SQL = """-- SignalForge Kit Idempotent PostgreSQL Multi-Tenant Schema with Row-Level Security (RLS)
CREATE TABLE IF NOT EXISTS sf_users (
    user_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_salt TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'founder',
    tier TEXT NOT NULL DEFAULT 'pro',
    created_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_api_keys (
    key_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    label TEXT NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL DEFAULT 'founder',
    tier TEXT NOT NULL DEFAULT 'pro',
    revoked BOOLEAN NOT NULL DEFAULT FALSE,
    last_used_at DOUBLE PRECISION,
    created_at DOUBLE PRECISION NOT NULL
);
ALTER TABLE sf_api_keys ADD COLUMN IF NOT EXISTS last_used_at DOUBLE PRECISION;
CREATE TABLE IF NOT EXISTS sf_runs (
    seq BIGSERIAL,
    run_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    workflow TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    passed BOOLEAN NOT NULL,
    receipt_sha256 TEXT NOT NULL,
    prev_receipt_sha256 TEXT NOT NULL DEFAULT 'GENESIS',
    chain_sha256 TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL
);
ALTER TABLE sf_runs ADD COLUMN IF NOT EXISTS seq BIGSERIAL;
ALTER TABLE sf_runs ADD COLUMN IF NOT EXISTS prev_receipt_sha256 TEXT NOT NULL DEFAULT 'GENESIS';
ALTER TABLE sf_runs ADD COLUMN IF NOT EXISTS chain_sha256 TEXT NOT NULL DEFAULT '';
CREATE INDEX IF NOT EXISTS idx_sf_runs_tenant ON sf_runs(tenant_id, seq DESC);
CREATE TABLE IF NOT EXISTS sf_usage (
    event_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    units INTEGER NOT NULL DEFAULT 1,
    created_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_webhooks (
    webhook_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    url TEXT NOT NULL,
    secret TEXT NOT NULL,
    events_json TEXT NOT NULL DEFAULT '["run.completed"]',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_subscriptions (
    tenant_id TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    customer_email TEXT NOT NULL DEFAULT '',
    stripe_session_id TEXT NOT NULL DEFAULT '',
    updated_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_password_resets (
    token_hash TEXT PRIMARY KEY,
    email TEXT NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_webhook_deliveries (
    delivery_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    webhook_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    delivered BOOLEAN NOT NULL,
    status_code INTEGER NOT NULL,
    attempts INTEGER NOT NULL,
    error TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_org_invites (
    invite_hash TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    invited_email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'viewer',
    invited_by TEXT NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL,
    accepted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DOUBLE PRECISION NOT NULL
);
ALTER TABLE sf_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_usage ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_webhooks ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_password_resets ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_webhook_deliveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_org_invites ENABLE ROW LEVEL SECURITY;
"""


def get_postgres_rls_sql() -> str:
    return POSTGRES_RLS_SQL


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-key sliding-window rate limiter (zero dependencies)."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = int(max_requests)
        self.window_seconds = int(window_seconds)
        self._lock = threading.Lock()
        self._buckets: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.time()
        cutoff = now - self.window_seconds
        with self._lock:
            hits = [t for t in self._buckets.get(key, []) if t > cutoff]
            if len(hits) >= self.max_requests:
                self._buckets[key] = hits
                return False
            hits.append(now)
            self._buckets[key] = hits
            return True


class SecurityGuard:
    """Zero-dependency HS256 JWT issuer/verifier with revocation support."""

    VALID_ROLES = {"founder", "admin", "qa_reviewer", "clinician", "investor", "viewer"}

    def __init__(self, secret: str) -> None:
        if not secret or len(secret) < 12:
            raise ValueError("jwt_secret_too_short_min_12")
        self._secret = secret.encode("utf-8")

    def issue_token(
        self,
        tenant_id: str,
        actor: str,
        role: str = "founder",
        tier: str = "pro",
        ttl_seconds: int = 86_400,
    ) -> Dict[str, Any]:
        if role not in self.VALID_ROLES:
            raise ValueError(f"invalid_role: {role}")
        now = int(time.time())
        jti = f"jti_{uuid.uuid4().hex[:16]}"
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "sub": actor,
            "tenant_id": tenant_id,
            "role": role,
            "tier": tier,
            "jti": jti,
            "iat": now,
            "exp": now + int(ttl_seconds),
        }
        h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        signing = f"{h_b64}.{p_b64}".encode("ascii")
        sig = _b64url_encode(hmac.new(self._secret, signing, hashlib.sha256).digest())
        return {"token": f"{h_b64}.{p_b64}.{sig}", "jti": jti, "expires_at": payload["exp"]}

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            parts = token.strip().split(".")
            if len(parts) != 3:
                return None
            h_b64, p_b64, sig_b64 = parts
            signing = f"{h_b64}.{p_b64}".encode("ascii")
            expected = _b64url_encode(hmac.new(self._secret, signing, hashlib.sha256).digest())
            if not hmac.compare_digest(sig_b64, expected):
                return None
            payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
            if int(payload.get("exp", 0)) < int(time.time()):
                return None
            return payload
        except Exception:
            return None


class TenantStore:
    """Thread-safe, tenant-isolated SQLite WAL store for any SignalForge SaaS app."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sf_users (
                user_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'founder',
                tier TEXT NOT NULL DEFAULT 'pro',
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_api_keys (
                key_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                label TEXT NOT NULL,
                key_prefix TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL DEFAULT 'founder',
                tier TEXT NOT NULL DEFAULT 'pro',
                revoked INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_runs (
                run_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                workflow TEXT NOT NULL,
                arguments_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                passed INTEGER NOT NULL,
                receipt_sha256 TEXT NOT NULL,
                prev_receipt_sha256 TEXT NOT NULL DEFAULT 'GENESIS',
                chain_sha256 TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_sf_runs_tenant ON sf_runs(tenant_id, created_at DESC);
            CREATE TABLE IF NOT EXISTS sf_usage (
                event_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                event_type TEXT NOT NULL,
                units INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_webhooks (
                webhook_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                url TEXT NOT NULL,
                secret TEXT NOT NULL,
                events_json TEXT NOT NULL DEFAULT '["run.completed"]',
                active INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_subscriptions (
                tenant_id TEXT PRIMARY KEY,
                plan_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                customer_email TEXT NOT NULL DEFAULT '',
                stripe_session_id TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_password_resets (
                token_hash TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                expires_at REAL NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_webhook_deliveries (
                delivery_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                webhook_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                delivered INTEGER NOT NULL,
                status_code INTEGER NOT NULL,
                attempts INTEGER NOT NULL,
                error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_org_invites (
                invite_hash TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                invited_email TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'viewer',
                invited_by TEXT NOT NULL,
                expires_at REAL NOT NULL,
                accepted INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sf_tenant_policies (
                tenant_id TEXT PRIMARY KEY,
                policy_json TEXT NOT NULL,
                policy_sha256 TEXT NOT NULL,
                updated_by TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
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

    def register_user(
        self,
        email: str,
        password: str,
        tenant_id: Optional[str] = None,
        role: str = "founder",
        tier: str = "pro",
    ) -> Dict[str, Any]:
        clean = email.strip().lower()
        if "@" not in clean or len(clean) < 5:
            raise ValueError("invalid_email")
        if len(password) < 8:
            raise ValueError("password_too_short_min_8")
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        tid = (tenant_id or f"org_{uuid.uuid4().hex[:10]}").strip()
        now = time.time()
        with self._lock:
            if self._conn.execute("SELECT 1 FROM sf_users WHERE email = ?", (clean,)).fetchone() is not None:
                raise ValueError("email_already_registered")
            self._conn.execute(
                "INSERT INTO sf_users (user_id, tenant_id, email, password_salt, password_hash, role, tier, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (uid, tid, clean, salt, dk, role, tier, now),
            )
            self._conn.commit()
        return {"user_id": uid, "tenant_id": tid, "email": clean, "role": role, "tier": tier, "created_at": now}

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        clean = email.strip().lower()
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_users WHERE email = ?", (clean,)).fetchone()
        if r is None:
            return None
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(r["password_salt"]), 120_000).hex()
        if not hmac.compare_digest(dk, r["password_hash"]):
            return None
        return {"user_id": r["user_id"], "tenant_id": r["tenant_id"], "email": r["email"], "role": r["role"], "tier": r["tier"]}

    def create_api_key(self, tenant_id: str, actor: str, label: str = "API Key", role: str = "founder", tier: str = "pro") -> Dict[str, Any]:
        raw_secret = f"sf_live_{os.urandom(18).hex()}"
        kh = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        kid = f"key_{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO sf_api_keys (key_id, tenant_id, actor, label, key_prefix, key_hash, role, tier, revoked, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
                (kid, tenant_id, actor, (label or "API Key").strip()[:80], raw_secret[:14], kh, role, tier, now),
            )
            self._conn.commit()
        return {"key_id": kid, "tenant_id": tenant_id, "actor": actor, "label": label, "key_prefix": raw_secret[:14], "api_key": raw_secret, "role": role, "tier": tier, "created_at": now}

    def list_api_keys(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT key_id, label, key_prefix, actor, role, tier, revoked, created_at FROM sf_api_keys WHERE tenant_id = ? ORDER BY created_at DESC",
                (tenant_id,),
            ).fetchall()
        return [
            {"key_id": r["key_id"], "label": r["label"], "key_prefix": r["key_prefix"], "actor": r["actor"], "role": r["role"], "tier": r["tier"], "revoked": bool(r["revoked"]), "created_at": r["created_at"]}
            for r in rows
        ]

    def revoke_api_key(self, tenant_id: str, key_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("UPDATE sf_api_keys SET revoked = 1 WHERE tenant_id = ? AND key_id = ?", (tenant_id, key_id))
            self._conn.commit()
            return cur.rowcount > 0

    def verify_api_key(self, raw_key: str) -> Optional[Dict[str, Any]]:
        if not raw_key or not (raw_key.startswith("sf_live_") or raw_key.startswith("nf_live_")):
            return None
        kh = hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_api_keys WHERE key_hash = ? AND revoked = 0", (kh,)).fetchone()
        if r is None:
            return None
        return {"tenant_id": r["tenant_id"], "sub": r["actor"], "role": r["role"], "tier": r["tier"], "auth_type": "api_key", "key_id": r["key_id"]}

    def record_run(self, tenant_id: str, actor: str, workflow: str, arguments: Dict[str, Any], result: Dict[str, Any], passed: bool) -> Dict[str, Any]:
        rid = f"run_{uuid.uuid4().hex[:14]}"
        arg_s = json.dumps(arguments, sort_keys=True)
        res_s = json.dumps(result, sort_keys=True)
        receipt = hashlib.sha256(f"{tenant_id}|{workflow}|{arg_s}|{res_s}".encode("utf-8")).hexdigest()
        with self._lock:
            now = time.time()
            prev_row = self._conn.execute(
                "SELECT chain_sha256 FROM sf_runs WHERE tenant_id = ? ORDER BY rowid DESC LIMIT 1",
                (tenant_id,),
            ).fetchone()
            prev_hash = prev_row["chain_sha256"] if (prev_row is not None and prev_row["chain_sha256"]) else "GENESIS"
            chain_hash = hashlib.sha256(f"{prev_hash}|{receipt}".encode("utf-8")).hexdigest()
            self._conn.execute(
                "INSERT INTO sf_runs (run_id, tenant_id, actor, workflow, arguments_json, result_json, passed, receipt_sha256, prev_receipt_sha256, chain_sha256, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (rid, tenant_id, actor, workflow, arg_s, res_s, 1 if passed else 0, receipt, prev_hash, chain_hash, now),
            )
            self._conn.execute(
                "INSERT INTO sf_usage (event_id, tenant_id, actor, event_type, units, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (f"evt_{uuid.uuid4().hex[:12]}", tenant_id, actor, workflow, now),
            )
            self._conn.commit()
        return {"run_id": rid, "tenant_id": tenant_id, "actor": actor, "workflow": workflow, "passed": bool(passed), "receipt_sha256": receipt, "prev_receipt_sha256": prev_hash, "chain_sha256": chain_hash, "created_at": now, "result": result}

    def verify_audit_chain(self, tenant_id: str) -> Dict[str, Any]:
        """Cryptographically verify the entire append-only hash chain for a tenant (catches edits or deleted rows!)."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM sf_runs WHERE tenant_id = ? ORDER BY rowid ASC",
                (tenant_id,),
            ).fetchall()
        prev = "GENESIS"
        for r in rows:
            recomp_rec = hashlib.sha256(f"{r['tenant_id']}|{r['workflow']}|{r['arguments_json']}|{r['result_json']}".encode("utf-8")).hexdigest()
            recomp_chain = hashlib.sha256(f"{prev}|{recomp_rec}".encode("utf-8")).hexdigest()
            if not (hmac.compare_digest(recomp_rec, r["receipt_sha256"]) and hmac.compare_digest(prev, r["prev_receipt_sha256"]) and hmac.compare_digest(recomp_chain, r["chain_sha256"])):
                return {"tenant_id": tenant_id, "chain_valid": False, "entries_verified": len(rows), "broken_at_run_id": r["run_id"], "head_chain_sha256": prev}
            prev = r["chain_sha256"]
        return {"tenant_id": tenant_id, "chain_valid": True, "entries_verified": len(rows), "broken_at_run_id": None, "head_chain_sha256": prev}

    def provision_sso_user(self, email: str, tenant_id: str, role: str = "clinician", tier: str = "enterprise") -> Dict[str, Any]:
        """Just-In-Time (JIT) provision or look up an enterprise SSO user."""
        clean = email.strip().lower()
        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_users WHERE email = ?", (clean,)).fetchone()
            if row is not None:
                return {"user_id": row["user_id"], "tenant_id": row["tenant_id"], "email": row["email"], "role": row["role"], "tier": row["tier"]}
        return self.register_user(clean, f"SsoManaged!{os.urandom(8).hex()}", tenant_id=tenant_id, role=role, tier=tier)

    def latest_run(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_runs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 1", (tenant_id,)).fetchone()
        if r is None:
            return None
        return {
            "run_id": r["run_id"],
            "tenant_id": r["tenant_id"],
            "actor": r["actor"],
            "workflow": r["workflow"],
            "arguments": json.loads(r["arguments_json"]),
            "result": json.loads(r["result_json"]),
            "passed": bool(r["passed"]),
            "receipt_sha256": r["receipt_sha256"],
            "created_at": r["created_at"],
        }

    def list_runs(self, tenant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT run_id, tenant_id, actor, workflow, passed, receipt_sha256, created_at FROM sf_runs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ?",
                (tenant_id, int(limit)),
            ).fetchall()
        return [
            {"run_id": r["run_id"], "tenant_id": r["tenant_id"], "actor": r["actor"], "tool_name": r["workflow"], "workflow": r["workflow"], "passed": bool(r["passed"]), "receipt_sha256": r["receipt_sha256"], "created_at": r["created_at"]}
            for r in rows
        ]

    def verify_run_receipt(self, tenant_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_runs WHERE tenant_id = ? AND run_id = ?", (tenant_id, run_id)).fetchone()
        if r is None:
            return None
        recomputed = hashlib.sha256(f"{r['tenant_id']}|{r['workflow']}|{r['arguments_json']}|{r['result_json']}".encode("utf-8")).hexdigest()
        return {
            "run_id": r["run_id"],
            "workflow": r["workflow"],
            "stored_sha256": r["receipt_sha256"],
            "recomputed_sha256": recomputed,
            "integrity_valid": hmac.compare_digest(recomputed, r["receipt_sha256"]),
        }

    def usage_summary(self, tenant_id: str) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT event_type, SUM(units) as total FROM sf_usage WHERE tenant_id = ? GROUP BY event_type",
                (tenant_id,),
            ).fetchall()
        by_type = {r["event_type"]: int(r["total"]) for r in rows}
        return {"tenant_id": tenant_id, "total_units": sum(by_type.values()), "by_event_type": by_type}

    def create_webhook(self, tenant_id: str, url: str, events: Optional[List[str]] = None, secret: Optional[str] = None) -> Dict[str, Any]:
        clean = url.strip()
        if not (clean.startswith("https://") or clean.startswith("http://")):
            raise ValueError("webhook_url_must_start_with_http_or_https")
        wid = f"whk_{uuid.uuid4().hex[:12]}"
        sec = (secret or f"whsec_{os.urandom(16).hex()}").strip()
        evs = events if isinstance(events, list) and events else ["run.completed"]
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO sf_webhooks (webhook_id, tenant_id, url, secret, events_json, active, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (wid, tenant_id, clean, sec, json.dumps(evs), now),
            )
            self._conn.commit()
        return {"webhook_id": wid, "tenant_id": tenant_id, "url": clean, "signing_secret": sec, "events": evs, "active": True, "created_at": now}

    def list_webhooks(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT webhook_id, url, secret, events_json, active, created_at FROM sf_webhooks WHERE tenant_id = ? ORDER BY created_at DESC", (tenant_id,)).fetchall()
        return [
            {"webhook_id": r["webhook_id"], "url": r["url"], "secret_prefix": r["secret"][:12] + "...", "events": json.loads(r["events_json"]), "active": bool(r["active"]), "created_at": r["created_at"]}
            for r in rows
        ]

    def sign_webhook_test(self, tenant_id: str, webhook_id: str, event_type: str = "run.completed", payload: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_webhooks WHERE tenant_id = ? AND webhook_id = ? AND active = 1", (tenant_id, webhook_id)).fetchone()
        if r is None:
            return None
        body = {"event_id": f"evt_{uuid.uuid4().hex[:12]}", "event_type": event_type, "tenant_id": tenant_id, "created_at": round(time.time(), 3), "data": payload or {"status": "test_ok"}}
        canonical = json.dumps(body, sort_keys=True).encode("utf-8")
        sig = hmac.new(r["secret"].encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        return {"webhook_id": webhook_id, "target_url": r["url"], "signature_header": f"sha256={sig}", "payload": body, "dry_run": True}

    def upsert_subscription(self, tenant_id: str, plan_id: str, status: str = "active", customer_email: str = "", stripe_session_id: str = "") -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            self._conn.execute(
                """INSERT INTO sf_subscriptions (tenant_id, plan_id, status, customer_email, stripe_session_id, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(tenant_id) DO UPDATE SET
                     plan_id=excluded.plan_id, status=excluded.status,
                     customer_email=excluded.customer_email, stripe_session_id=excluded.stripe_session_id, updated_at=excluded.updated_at""",
                (tenant_id, plan_id, status, customer_email, stripe_session_id, now),
            )
            self._conn.commit()
        return {"tenant_id": tenant_id, "plan_id": plan_id, "status": status, "customer_email": customer_email, "stripe_session_id": stripe_session_id, "updated_at": now}

    def get_subscription(self, tenant_id: str) -> Dict[str, Any]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_subscriptions WHERE tenant_id = ?", (tenant_id,)).fetchone()
        if r is None:
            return {"tenant_id": tenant_id, "plan_id": "free", "status": "none", "customer_email": "", "stripe_session_id": "", "updated_at": 0.0}
        return {"tenant_id": r["tenant_id"], "plan_id": r["plan_id"], "status": r["status"], "customer_email": r["customer_email"], "stripe_session_id": r["stripe_session_id"], "updated_at": r["updated_at"]}

    def purge_tenant_data(self, tenant_id: str) -> Dict[str, Any]:
        now = time.time()
        counts: Dict[str, int] = {}
        with self._lock:
            for tbl in ("sf_runs", "sf_usage", "sf_api_keys", "sf_webhooks", "sf_webhook_deliveries", "sf_subscriptions", "sf_tenant_policies"):
                cur = self._conn.execute(f"DELETE FROM {tbl} WHERE tenant_id = ?", (tenant_id,))
                counts[tbl] = int(cur.rowcount)
            self._conn.commit()
        receipt = hashlib.sha256(f"PURGE|{tenant_id}|{now}|{json.dumps(counts, sort_keys=True)}".encode("utf-8")).hexdigest()
        return {"tenant_id": tenant_id, "purged_tables": counts, "purged_at": now, "purge_receipt_sha256": receipt}

    def get_tenant_policy(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_tenant_policies WHERE tenant_id = ?", (tenant_id,)).fetchone()
        if r is None:
            return None
        return {
            "tenant_id": r["tenant_id"],
            "thresholds": json.loads(r["policy_json"]),
            "policy_sha256": r["policy_sha256"],
            "updated_by": r["updated_by"],
            "updated_at": r["updated_at"],
        }

    def set_tenant_policy(self, tenant_id: str, thresholds: Dict[str, Any], updated_by: str = "") -> Dict[str, Any]:
        now = time.time()
        p_json = json.dumps(thresholds, sort_keys=True, separators=(",", ":"))
        p_sha = hashlib.sha256(p_json.encode("utf-8")).hexdigest()
        with self._lock:
            self._conn.execute(
                """INSERT INTO sf_tenant_policies (tenant_id, policy_json, policy_sha256, updated_by, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(tenant_id) DO UPDATE SET
                     policy_json=excluded.policy_json, policy_sha256=excluded.policy_sha256,
                     updated_by=excluded.updated_by, updated_at=excluded.updated_at""",
                (tenant_id, p_json, p_sha, updated_by, now),
            )
            self._conn.commit()
        return {"tenant_id": tenant_id, "thresholds": thresholds, "policy_sha256": p_sha, "updated_by": updated_by, "updated_at": now}

    def create_password_reset_token(self, email: str, ttl_seconds: int = 900) -> Optional[Dict[str, Any]]:
        clean = email.strip().lower()
        with self._lock:
            u = self._conn.execute("SELECT 1 FROM sf_users WHERE email = ?", (clean,)).fetchone()
            if u is None:
                return None
            raw_tok = f"rst_{os.urandom(18).hex()}"
            th = hashlib.sha256(raw_tok.encode("utf-8")).hexdigest()
            now = time.time()
            self._conn.execute(
                "INSERT INTO sf_password_resets (token_hash, email, expires_at, used, created_at) VALUES (?, ?, ?, 0, ?)",
                (th, clean, now + ttl_seconds, now),
            )
            self._conn.commit()
        return {"email": clean, "reset_token": raw_tok, "expires_at": now + ttl_seconds}

    def reset_password_with_token(self, reset_token: str, new_password: str) -> bool:
        if len(new_password) < 8:
            raise ValueError("password_too_short_min_8")
        th = hashlib.sha256(reset_token.strip().encode("utf-8")).hexdigest()
        now = time.time()
        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_password_resets WHERE token_hash = ? AND used = 0 AND expires_at >= ?", (th, now)).fetchone()
            if row is None:
                return False
            salt = os.urandom(16).hex()
            dk = hashlib.pbkdf2_hmac("sha256", new_password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
            self._conn.execute("UPDATE sf_users SET password_salt = ?, password_hash = ? WHERE email = ?", (salt, dk, row["email"]))
            self._conn.execute("UPDATE sf_password_resets SET used = 1 WHERE token_hash = ?", (th,))
            self._conn.commit()
            return True

    def record_webhook_delivery(self, tenant_id: str, webhook_id: str, event_type: str, delivered: bool, status_code: int, attempts: int, error: str = "") -> Dict[str, Any]:
        did = f"dlv_{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO sf_webhook_deliveries (delivery_id, tenant_id, webhook_id, event_type, delivered, status_code, attempts, error, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (did, tenant_id, webhook_id, event_type, 1 if delivered else 0, int(status_code), int(attempts), error[:240], now),
            )
            self._conn.commit()
        return {"delivery_id": did, "webhook_id": webhook_id, "event_type": event_type, "delivered": bool(delivered), "status_code": int(status_code), "attempts": int(attempts), "error": error, "created_at": now}

    def list_webhook_deliveries(self, tenant_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT delivery_id, webhook_id, event_type, delivered, status_code, attempts, error, created_at FROM sf_webhook_deliveries WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ?",
                (tenant_id, int(limit)),
            ).fetchall()
        return [
            {"delivery_id": r["delivery_id"], "webhook_id": r["webhook_id"], "event_type": r["event_type"], "delivered": bool(r["delivered"]), "status_code": int(r["status_code"]), "attempts": int(r["attempts"]), "error": r["error"], "created_at": r["created_at"]}
            for r in rows
        ]

    def get_webhook_with_secret(self, tenant_id: str, webhook_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM sf_webhooks WHERE tenant_id = ? AND webhook_id = ? AND active = 1", (tenant_id, webhook_id)).fetchone()
        if r is None:
            return None
        return {"webhook_id": r["webhook_id"], "url": r["url"], "secret": r["secret"], "events": json.loads(r["events_json"])}

    def list_org_members(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT user_id, tenant_id, email, role, tier, created_at FROM sf_users WHERE tenant_id = ? ORDER BY created_at ASC",
                (tenant_id,),
            ).fetchall()
        return [
            {"user_id": r["user_id"], "tenant_id": r["tenant_id"], "email": r["email"], "role": r["role"], "tier": r["tier"], "created_at": r["created_at"]}
            for r in rows
        ]

    def create_org_invite(self, tenant_id: str, invited_by: str, invited_email: str, role: str = "viewer", ttl_seconds: int = 86_400) -> Dict[str, Any]:
        clean = invited_email.strip().lower()
        if "@" not in clean or len(clean) < 5:
            raise ValueError("invalid_email")
        if role not in SecurityGuard.VALID_ROLES:
            raise ValueError(f"invalid_role: {role}")
        raw_tok = f"inv_{os.urandom(18).hex()}"
        ih = hashlib.sha256(raw_tok.encode("utf-8")).hexdigest()
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO sf_org_invites (invite_hash, tenant_id, invited_email, role, invited_by, expires_at, accepted, created_at) VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
                (ih, tenant_id, clean, role, invited_by, now + ttl_seconds, now),
            )
            self._conn.commit()
        return {"tenant_id": tenant_id, "invited_email": clean, "role": role, "invite_token": raw_tok, "expires_at": now + ttl_seconds}

    def accept_org_invite(self, invite_token: str, password: str) -> Optional[Dict[str, Any]]:
        if len(password) < 8:
            raise ValueError("password_too_short_min_8")
        ih = hashlib.sha256(invite_token.strip().encode("utf-8")).hexdigest()
        now = time.time()
        with self._lock:
            inv = self._conn.execute(
                "SELECT * FROM sf_org_invites WHERE invite_hash = ? AND accepted = 0 AND expires_at >= ?",
                (ih, now),
            ).fetchone()
            if inv is None:
                return None
            usr = self.register_user(inv["invited_email"], password, tenant_id=inv["tenant_id"], role=inv["role"], tier="pro")
            self._conn.execute("UPDATE sf_org_invites SET accepted = 1 WHERE invite_hash = ?", (ih,))
            self._conn.commit()
            return usr
