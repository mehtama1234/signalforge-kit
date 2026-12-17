"""signalforge.postgres_adapter — Production PostgreSQL 16 Row-Level Security (RLS) Store, Advisory Locks & Transaction Context.

Auto-selects PostgreSQL 16 RLS (`PostgresTenantStore` + `PostgresApprovalGateStore`) when
`DATABASE_URL` (`postgres://` / `postgresql://`) and `psycopg` are present;
falls back seamlessly to tenant-isolated SQLite WAL (`TenantStore` + `ApprovalGateStore`) with zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import queue
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from signalforge.approvals import ApprovalGateStore
from signalforge.core import SecurityGuard, TenantStore, get_postgres_rls_sql
from signalforge.evidence import build_branded_pdf

_SCHEMA_ADVISORY_LOCK_ID = 872341901


def build_rls_session_sql(tenant_id: str) -> str:
    """Return parameterized PostgreSQL RLS session-binding statement for multi-tenant isolation."""
    clean = "".join(c for c in tenant_id.strip() if c.isalnum() or c in ("_", "-", "."))
    if not clean:
        raise ValueError("invalid_tenant_id_for_rls")
    return f"SET LOCAL app.tenant_id = '{clean}';"


def build_postgres_rls_policies_sql() -> str:
    """Full idempotent PostgreSQL 16 schema, FORCE RLS policies, sf_app_user role, and SECURITY DEFINER pre-auth helpers."""
    base = get_postgres_rls_sql().strip()
    extra_tables = """
CREATE TABLE IF NOT EXISTS sf_tenant_policies (
    tenant_id TEXT PRIMARY KEY,
    policy_json TEXT NOT NULL,
    policy_sha256 TEXT NOT NULL,
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at DOUBLE PRECISION NOT NULL
);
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
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS sf_approval_votes (
    seq BIGSERIAL,
    vote_id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL DEFAULT 'default',
    approver TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'reviewer',
    decision TEXT NOT NULL,
    comment TEXT NOT NULL DEFAULT '',
    vote_sha256 TEXT NOT NULL,
    created_at DOUBLE PRECISION NOT NULL,
    UNIQUE(request_id, approver)
);
ALTER TABLE sf_approval_votes ADD COLUMN IF NOT EXISTS seq BIGSERIAL;
ALTER TABLE sf_approval_votes ADD COLUMN IF NOT EXISTS tenant_id TEXT NOT NULL DEFAULT 'default';
ALTER TABLE sf_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_users FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_api_keys FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_runs FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_usage FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_webhooks FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_subscriptions FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_password_resets FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_webhook_deliveries FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_org_invites FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_tenant_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_tenant_policies FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_approval_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_approval_requests FORCE ROW LEVEL SECURITY;
ALTER TABLE sf_approval_votes ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_approval_votes FORCE ROW LEVEL SECURITY;
"""
    role_and_grants = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'sf_app_user') THEN
        CREATE ROLE sf_app_user LOGIN PASSWORD 'sf_app_pass' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    ELSE
        ALTER ROLE sf_app_user NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END $$;
GRANT USAGE ON SCHEMA public TO sf_app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO sf_app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sf_app_user;
REVOKE ALL ON TABLE sf_password_resets FROM sf_app_user;
"""
    policies = """
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'sf_users',
        'sf_api_keys',
        'sf_runs',
        'sf_usage',
        'sf_webhooks',
        'sf_webhook_deliveries',
        'sf_org_invites',
        'sf_subscriptions',
        'sf_tenant_policies',
        'sf_approval_requests',
        'sf_approval_votes'
    ] LOOP
        EXECUTE format('DROP POLICY IF EXISTS tenant_isolation_%s ON %I', tbl, tbl);
        EXECUTE format(
            'CREATE POLICY tenant_isolation_%s ON %I '
            'USING (tenant_id = COALESCE(NULLIF(current_setting(''app.tenant_id'', true), ''''), NULLIF(current_setting(''app.current_tenant_id'', true), ''''))) '
            'WITH CHECK (tenant_id = COALESCE(NULLIF(current_setting(''app.tenant_id'', true), ''''), NULLIF(current_setting(''app.current_tenant_id'', true), '''')))',
            tbl, tbl
        );
    END LOOP;
END $$;
"""
    security_definer_helpers = """
CREATE OR REPLACE FUNCTION sf_lookup_api_key(p_key_hash TEXT)
RETURNS TABLE(key_id TEXT, tenant_id TEXT, actor TEXT, role TEXT, tier TEXT, revoked BOOLEAN)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    UPDATE sf_api_keys k
    SET last_used_at = EXTRACT(EPOCH FROM clock_timestamp())
    WHERE k.key_hash = p_key_hash AND k.revoked = FALSE;

    RETURN QUERY
    SELECT k.key_id, k.tenant_id, k.actor, k.role, k.tier, k.revoked
    FROM sf_api_keys k
    WHERE k.key_hash = p_key_hash AND k.revoked = FALSE
    LIMIT 1;
END;
$$;

CREATE OR REPLACE FUNCTION sf_lookup_org_invite(p_invite_hash TEXT, p_now DOUBLE PRECISION)
RETURNS TABLE(invite_hash TEXT, tenant_id TEXT, invited_email TEXT, role TEXT, expires_at DOUBLE PRECISION, accepted BOOLEAN)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT i.invite_hash, i.tenant_id, i.invited_email, i.role, i.expires_at, i.accepted
    FROM sf_org_invites i
    WHERE i.invite_hash = p_invite_hash AND i.accepted = FALSE AND i.expires_at >= p_now
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION sf_register_user(
    p_user_id TEXT,
    p_tenant_id TEXT,
    p_email TEXT,
    p_password_salt TEXT,
    p_password_hash TEXT,
    p_role TEXT,
    p_tier TEXT,
    p_created_at DOUBLE PRECISION
)
RETURNS TABLE(user_id TEXT, tenant_id TEXT, email TEXT, role TEXT, tier TEXT, created_at DOUBLE PRECISION)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM sf_users u WHERE u.email = p_email) THEN
        RAISE EXCEPTION 'email_already_registered';
    END IF;
    INSERT INTO sf_users (user_id, tenant_id, email, password_salt, password_hash, role, tier, created_at)
    VALUES (p_user_id, p_tenant_id, p_email, p_password_salt, p_password_hash, p_role, p_tier, p_created_at);

    RETURN QUERY
    SELECT u.user_id, u.tenant_id, u.email, u.role, u.tier, u.created_at
    FROM sf_users u
    WHERE u.user_id = p_user_id;
END;
$$;

CREATE OR REPLACE FUNCTION sf_authenticate_user(p_email TEXT)
RETURNS TABLE(user_id TEXT, tenant_id TEXT, email TEXT, password_salt TEXT, password_hash TEXT, role TEXT, tier TEXT)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT u.user_id, u.tenant_id, u.email, u.password_salt, u.password_hash, u.role, u.tier
    FROM sf_users u
    WHERE u.email = p_email
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION sf_provision_sso_user(
    p_user_id TEXT,
    p_tenant_id TEXT,
    p_email TEXT,
    p_password_salt TEXT,
    p_password_hash TEXT,
    p_role TEXT,
    p_tier TEXT,
    p_created_at DOUBLE PRECISION
)
RETURNS TABLE(user_id TEXT, tenant_id TEXT, email TEXT, role TEXT, tier TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sf_users u WHERE u.email = p_email) THEN
        INSERT INTO sf_users (user_id, tenant_id, email, password_salt, password_hash, role, tier, created_at)
        VALUES (p_user_id, p_tenant_id, p_email, p_password_salt, p_password_hash, p_role, p_tier, p_created_at);
    END IF;
    RETURN QUERY
    SELECT u.user_id, u.tenant_id, u.email, u.role, u.tier
    FROM sf_users u
    WHERE u.email = p_email
    LIMIT 1;
END;
$$;

CREATE OR REPLACE FUNCTION sf_create_password_reset_token(
    p_email TEXT,
    p_token_hash TEXT,
    p_expires_at DOUBLE PRECISION,
    p_created_at DOUBLE PRECISION
)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sf_users u WHERE u.email = p_email) THEN
        RETURN FALSE;
    END IF;
    INSERT INTO sf_password_resets (token_hash, email, expires_at, used, created_at)
    VALUES (p_token_hash, p_email, p_expires_at, FALSE, p_created_at);
    RETURN TRUE;
END;
$$;

CREATE OR REPLACE FUNCTION sf_reset_password_with_token(
    p_token_hash TEXT,
    p_now DOUBLE PRECISION,
    p_new_salt TEXT,
    p_new_hash TEXT
)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_email TEXT;
BEGIN
    SELECT r.email INTO v_email
    FROM sf_password_resets r
    WHERE r.token_hash = p_token_hash AND r.used = FALSE AND r.expires_at >= p_now
    FOR UPDATE;

    IF v_email IS NULL THEN
        RETURN FALSE;
    END IF;

    UPDATE sf_users u SET password_salt = p_new_salt, password_hash = p_new_hash WHERE u.email = v_email;
    UPDATE sf_password_resets r SET used = TRUE WHERE r.token_hash = p_token_hash;
    RETURN TRUE;
END;
$$;

CREATE OR REPLACE FUNCTION sf_accept_org_invite(
    p_invite_hash TEXT,
    p_user_id TEXT,
    p_password_salt TEXT,
    p_password_hash TEXT,
    p_now DOUBLE PRECISION
)
RETURNS TABLE(user_id TEXT, tenant_id TEXT, email TEXT, role TEXT, tier TEXT, created_at DOUBLE PRECISION)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_tenant TEXT;
    v_email TEXT;
    v_role TEXT;
BEGIN
    SELECT i.tenant_id, i.invited_email, i.role
    INTO v_tenant, v_email, v_role
    FROM sf_org_invites i
    WHERE i.invite_hash = p_invite_hash AND i.accepted = FALSE AND i.expires_at >= p_now
    FOR UPDATE;

    IF v_tenant IS NULL THEN
        RETURN;
    END IF;

    IF EXISTS (SELECT 1 FROM sf_users u WHERE u.email = v_email) THEN
        RAISE EXCEPTION 'email_already_registered';
    END IF;

    INSERT INTO sf_users (user_id, tenant_id, email, password_salt, password_hash, role, tier, created_at)
    VALUES (p_user_id, v_tenant, v_email, p_password_salt, p_password_hash, v_role, 'pro', p_now);

    UPDATE sf_org_invites i SET accepted = TRUE WHERE i.invite_hash = p_invite_hash;

    RETURN QUERY
    SELECT u.user_id, u.tenant_id, u.email, u.role, u.tier, u.created_at
    FROM sf_users u
    WHERE u.user_id = p_user_id;
END;
$$;

REVOKE ALL ON FUNCTION sf_lookup_api_key(TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_lookup_api_key(TEXT) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_lookup_org_invite(TEXT, DOUBLE PRECISION) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_lookup_org_invite(TEXT, DOUBLE PRECISION) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_register_user(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_register_user(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_authenticate_user(TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_authenticate_user(TEXT) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_provision_sso_user(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_provision_sso_user(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_create_password_reset_token(TEXT, TEXT, DOUBLE PRECISION, DOUBLE PRECISION) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_create_password_reset_token(TEXT, TEXT, DOUBLE PRECISION, DOUBLE PRECISION) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_reset_password_with_token(TEXT, DOUBLE PRECISION, TEXT, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_reset_password_with_token(TEXT, DOUBLE PRECISION, TEXT, TEXT) TO sf_app_user;
REVOKE ALL ON FUNCTION sf_accept_org_invite(TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION sf_accept_org_invite(TEXT, TEXT, TEXT, TEXT, DOUBLE PRECISION) TO sf_app_user;
"""
    return (
        base
        + "\n"
        + extra_tables.strip()
        + "\n"
        + role_and_grants.strip()
        + "\n"
        + policies.strip()
        + "\n"
        + security_definer_helpers.strip()
        + "\n"
    )


def ensure_postgres_rls_schema(database_url: str) -> Dict[str, Any]:
    """Idempotently apply PostgreSQL 16 schema, RLS policies, sf_app_user grants, and SECURITY DEFINER helpers under a cluster advisory lock."""
    import psycopg  # type: ignore

    sql = build_postgres_rls_policies_sql()
    with psycopg.connect(database_url, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_lock(%s)", (_SCHEMA_ADVISORY_LOCK_ID,))
            try:
                cur.execute(sql)
                cur.execute("SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public'")
                row = cur.fetchone()
                cnt = int(row[0]) if row else 0
            finally:
                cur.execute("SELECT pg_advisory_unlock(%s)", (_SCHEMA_ADVISORY_LOCK_ID,))
    return {"ok": True, "tables": cnt}


class PostgresRLSConnectionPlan:
    """Validates DATABASE_URL and provides a bounded, thread-safe psycopg RLS connection pool."""

    def __init__(self, database_url: str, max_conns: Optional[int] = None) -> None:
        if not (database_url.startswith("postgres://") or database_url.startswith("postgresql://")):
            raise ValueError("database_url_must_be_postgresql")
        self.database_url = database_url
        self.max_conns = max(2, int(max_conns or os.environ.get("SF_PG_MAX_CONNS", "16")))
        self._pool: "queue.LifoQueue[Any]" = queue.LifoQueue(maxsize=self.max_conns)
        self._conns_lock = threading.Lock()
        self._conns: List[Any] = []
        self._closed = False

    @staticmethod
    def driver_available() -> bool:
        try:
            import psycopg  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    def _borrow_conn(self) -> Any:
        import psycopg  # type: ignore
        from psycopg.rows import dict_row  # type: ignore

        while True:
            if self._closed:
                raise RuntimeError("postgres_pool_closed")
            try:
                conn = self._pool.get_nowait()
                if not conn.closed:
                    return conn
                with self._conns_lock:
                    if conn in self._conns:
                        self._conns.remove(conn)
            except queue.Empty:
                break

        with self._conns_lock:
            self._conns = [c for c in self._conns if not c.closed]
            if len(self._conns) < self.max_conns:
                conn = psycopg.connect(self.database_url, row_factory=dict_row)
                self._conns.append(conn)
                return conn

        conn = self._pool.get(timeout=15.0)
        if conn.closed:
            with self._conns_lock:
                if conn in self._conns:
                    self._conns.remove(conn)
                conn = psycopg.connect(self.database_url, row_factory=dict_row)
                self._conns.append(conn)
        return conn

    def _return_conn(self, conn: Any, broken: bool = False) -> None:
        if broken or self._closed or conn.closed:
            with self._conns_lock:
                if conn in self._conns:
                    self._conns.remove(conn)
            try:
                conn.close()
            except Exception:
                pass
            return
        try:
            self._pool.put_nowait(conn)
        except queue.Full:
            with self._conns_lock:
                if conn in self._conns:
                    self._conns.remove(conn)
            try:
                conn.close()
            except Exception:
                pass

    def close(self) -> None:
        self._closed = True
        while True:
            try:
                self._pool.get_nowait()
            except queue.Empty:
                break
        with self._conns_lock:
            conns = list(self._conns)
            self._conns.clear()
        for c in conns:
            try:
                c.close()
            except Exception:
                pass

    @contextmanager
    def tenant_cursor(self, tenant_id: str) -> Iterator[Any]:
        clean = str(tenant_id or "").strip()
        if not clean:
            raise ValueError("tenant_id_required_for_rls")
        import psycopg  # type: ignore

        for attempt in range(2):
            conn = self._borrow_conn()
            broken = False
            yielded = False
            try:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("SET LOCAL ROLE sf_app_user")
                        cur.execute("SELECT set_config('app.tenant_id', %s, true)", (clean,))
                        yielded = True
                        yield cur
                return
            except psycopg.OperationalError:
                broken = True
                if yielded or attempt == 1:
                    raise
            finally:
                self._return_conn(conn, broken=broken)

    @contextmanager
    def preauth_cursor(self) -> Iterator[Any]:
        import psycopg  # type: ignore

        for attempt in range(2):
            conn = self._borrow_conn()
            broken = False
            yielded = False
            try:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("SET LOCAL ROLE sf_app_user")
                        yielded = True
                        yield cur
                return
            except psycopg.OperationalError:
                broken = True
                if yielded or attempt == 1:
                    raise
            finally:
                self._return_conn(conn, broken=broken)


class PostgresTenantStore:
    """PostgreSQL 16 RLS-backed multi-tenant store implementing the full TenantStore contract over psycopg."""

    def __init__(
        self,
        database_url: str,
        ensure_schema: bool = True,
        plan: Optional[PostgresRLSConnectionPlan] = None,
        owns_plan: Optional[bool] = None,
    ) -> None:
        self.database_url = database_url
        if ensure_schema:
            ensure_postgres_rls_schema(database_url)
        self._plan = plan or PostgresRLSConnectionPlan(database_url)
        self._owns_plan = (plan is None) if owns_plan is None else bool(owns_plan)

    def close(self) -> None:
        if self._owns_plan:
            self._plan.close()

    def healthcheck(self) -> Dict[str, Any]:
        with self._plan.preauth_cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM pg_tables WHERE schemaname = 'public'")
            tbl_cnt = int(cur.fetchone()["cnt"])
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relrowsecurity AND c.relforcerowsecurity"
            )
            rls_cnt = int(cur.fetchone()["cnt"])
        return {"db": "ok", "backend": "postgresql_rls", "tables": tbl_cnt, "rls_tables": rls_cnt}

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
        try:
            with self._plan.preauth_cursor() as cur:
                cur.execute(
                    "SELECT * FROM sf_register_user(%s, %s, %s, %s, %s, %s, %s, %s)",
                    (uid, tid, clean, salt, dk, role, tier, now),
                )
                r = cur.fetchone()
        except Exception as exc:
            if "email_already_registered" in str(exc):
                raise ValueError("email_already_registered") from exc
            raise
        return {
            "user_id": r["user_id"],
            "tenant_id": r["tenant_id"],
            "email": r["email"],
            "role": r["role"],
            "tier": r["tier"],
            "created_at": float(r["created_at"]),
        }

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        clean = email.strip().lower()
        with self._plan.preauth_cursor() as cur:
            cur.execute("SELECT * FROM sf_authenticate_user(%s)", (clean,))
            r = cur.fetchone()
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
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "INSERT INTO sf_api_keys (key_id, tenant_id, actor, label, key_prefix, key_hash, role, tier, revoked, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE, %s)",
                (kid, tenant_id, actor, (label or "API Key").strip()[:80], raw_secret[:14], kh, role, tier, now),
            )
        return {"key_id": kid, "tenant_id": tenant_id, "actor": actor, "label": label, "key_prefix": raw_secret[:14], "api_key": raw_secret, "role": role, "tier": tier, "created_at": now}

    def list_api_keys(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "SELECT key_id, label, key_prefix, actor, role, tier, revoked, created_at "
                "FROM sf_api_keys WHERE tenant_id = %s ORDER BY created_at DESC",
                (tenant_id,),
            )
            rows = cur.fetchall()
        return [
            {"key_id": r["key_id"], "label": r["label"], "key_prefix": r["key_prefix"], "actor": r["actor"], "role": r["role"], "tier": r["tier"], "revoked": bool(r["revoked"]), "created_at": float(r["created_at"])}
            for r in rows
        ]

    def revoke_api_key(self, tenant_id: str, key_id: str) -> bool:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("UPDATE sf_api_keys SET revoked = TRUE WHERE tenant_id = %s AND key_id = %s", (tenant_id, key_id))
            return cur.rowcount > 0

    def verify_api_key(self, raw_key: str) -> Optional[Dict[str, Any]]:
        if not raw_key or not (raw_key.startswith("sf_live_") or raw_key.startswith("nf_live_")):
            return None
        kh = hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()
        with self._plan.preauth_cursor() as cur:
            cur.execute("SELECT * FROM sf_lookup_api_key(%s)", (kh,))
            r = cur.fetchone()
        if r is None or bool(r["revoked"]):
            return None
        return {"tenant_id": r["tenant_id"], "sub": r["actor"], "role": r["role"], "tier": r["tier"], "auth_type": "api_key", "key_id": r["key_id"]}

    def record_run(self, tenant_id: str, actor: str, workflow: str, arguments: Dict[str, Any], result: Dict[str, Any], passed: bool) -> Dict[str, Any]:
        rid = f"run_{uuid.uuid4().hex[:14]}"
        arg_s = json.dumps(arguments, sort_keys=True)
        res_s = json.dumps(result, sort_keys=True)
        receipt = hashlib.sha256(f"{tenant_id}|{workflow}|{arg_s}|{res_s}".encode("utf-8")).hexdigest()
        now = time.time()
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (tenant_id,))
            cur.execute(
                "SELECT chain_sha256 FROM sf_runs WHERE tenant_id = %s ORDER BY seq DESC LIMIT 1",
                (tenant_id,),
            )
            prev_row = cur.fetchone()
            prev_hash = prev_row["chain_sha256"] if (prev_row is not None and prev_row["chain_sha256"]) else "GENESIS"
            chain_hash = hashlib.sha256(f"{prev_hash}|{receipt}".encode("utf-8")).hexdigest()
            cur.execute(
                "INSERT INTO sf_runs (run_id, tenant_id, actor, workflow, arguments_json, result_json, passed, receipt_sha256, prev_receipt_sha256, chain_sha256, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (rid, tenant_id, actor, workflow, arg_s, res_s, bool(passed), receipt, prev_hash, chain_hash, now),
            )
            cur.execute(
                "INSERT INTO sf_usage (event_id, tenant_id, actor, event_type, units, created_at) VALUES (%s, %s, %s, %s, 1, %s)",
                (f"evt_{uuid.uuid4().hex[:12]}", tenant_id, actor, workflow, now),
            )
        return {"run_id": rid, "tenant_id": tenant_id, "actor": actor, "workflow": workflow, "passed": bool(passed), "receipt_sha256": receipt, "prev_receipt_sha256": prev_hash, "chain_sha256": chain_hash, "created_at": now, "result": result}

    def verify_audit_chain(self, tenant_id: str) -> Dict[str, Any]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_runs WHERE tenant_id = %s ORDER BY seq ASC", (tenant_id,))
            rows = cur.fetchall()
        prev = "GENESIS"
        for r in rows:
            recomp_rec = hashlib.sha256(f"{r['tenant_id']}|{r['workflow']}|{r['arguments_json']}|{r['result_json']}".encode("utf-8")).hexdigest()
            recomp_chain = hashlib.sha256(f"{prev}|{recomp_rec}".encode("utf-8")).hexdigest()
            if not (hmac.compare_digest(recomp_rec, r["receipt_sha256"]) and hmac.compare_digest(prev, r["prev_receipt_sha256"]) and hmac.compare_digest(recomp_chain, r["chain_sha256"])):
                return {"tenant_id": tenant_id, "chain_valid": False, "entries_verified": len(rows), "broken_at_run_id": r["run_id"], "head_chain_sha256": prev}
            prev = r["chain_sha256"]
        return {"tenant_id": tenant_id, "chain_valid": True, "entries_verified": len(rows), "broken_at_run_id": None, "head_chain_sha256": prev}

    def provision_sso_user(self, email: str, tenant_id: str, role: str = "clinician", tier: str = "enterprise") -> Dict[str, Any]:
        clean = email.strip().lower()
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", f"SsoManaged!{os.urandom(8).hex()}".encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._plan.preauth_cursor() as cur:
            cur.execute(
                "SELECT * FROM sf_provision_sso_user(%s, %s, %s, %s, %s, %s, %s, %s)",
                (uid, tenant_id, clean, salt, dk, role, tier, now),
            )
            r = cur.fetchone()
        return {"user_id": r["user_id"], "tenant_id": r["tenant_id"], "email": r["email"], "role": r["role"], "tier": r["tier"]}

    def latest_run(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_runs WHERE tenant_id = %s ORDER BY seq DESC, created_at DESC LIMIT 1", (tenant_id,))
            r = cur.fetchone()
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
            "created_at": float(r["created_at"]),
        }

    def list_runs(self, tenant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "SELECT run_id, tenant_id, actor, workflow, passed, receipt_sha256, created_at "
                "FROM sf_runs WHERE tenant_id = %s ORDER BY seq DESC, created_at DESC LIMIT %s",
                (tenant_id, int(limit)),
            )
            rows = cur.fetchall()
        return [
            {"run_id": r["run_id"], "tenant_id": r["tenant_id"], "actor": r["actor"], "tool_name": r["workflow"], "workflow": r["workflow"], "passed": bool(r["passed"]), "receipt_sha256": r["receipt_sha256"], "created_at": float(r["created_at"])}
            for r in rows
        ]

    def verify_run_receipt(self, tenant_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_runs WHERE tenant_id = %s AND run_id = %s", (tenant_id, run_id))
            r = cur.fetchone()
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
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT event_type, SUM(units) AS total FROM sf_usage WHERE tenant_id = %s GROUP BY event_type", (tenant_id,))
            rows = cur.fetchall()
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
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "INSERT INTO sf_webhooks (webhook_id, tenant_id, url, secret, events_json, active, created_at) "
                "VALUES (%s, %s, %s, %s, %s, TRUE, %s)",
                (wid, tenant_id, clean, sec, json.dumps(evs), now),
            )
        return {"webhook_id": wid, "tenant_id": tenant_id, "url": clean, "signing_secret": sec, "events": evs, "active": True, "created_at": now}

    def list_webhooks(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT webhook_id, url, secret, events_json, active, created_at FROM sf_webhooks WHERE tenant_id = %s ORDER BY created_at DESC", (tenant_id,))
            rows = cur.fetchall()
        return [
            {"webhook_id": r["webhook_id"], "url": r["url"], "secret_prefix": r["secret"][:12] + "...", "events": json.loads(r["events_json"]), "active": bool(r["active"]), "created_at": float(r["created_at"])}
            for r in rows
        ]

    def sign_webhook_test(self, tenant_id: str, webhook_id: str, event_type: str = "run.completed", payload: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_webhooks WHERE tenant_id = %s AND webhook_id = %s AND active = TRUE", (tenant_id, webhook_id))
            r = cur.fetchone()
        if r is None:
            return None
        body = {"event_id": f"evt_{uuid.uuid4().hex[:12]}", "event_type": event_type, "tenant_id": tenant_id, "created_at": round(time.time(), 3), "data": payload or {"status": "test_ok"}}
        canonical = json.dumps(body, sort_keys=True).encode("utf-8")
        sig = hmac.new(r["secret"].encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        return {"webhook_id": webhook_id, "target_url": r["url"], "signature_header": f"sha256={sig}", "payload": body, "dry_run": True}

    def upsert_subscription(self, tenant_id: str, plan_id: str, status: str = "active", customer_email: str = "", stripe_session_id: str = "") -> Dict[str, Any]:
        now = time.time()
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                """INSERT INTO sf_subscriptions (tenant_id, plan_id, status, customer_email, stripe_session_id, updated_at)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (tenant_id) DO UPDATE SET
                     plan_id = EXCLUDED.plan_id,
                     status = EXCLUDED.status,
                     customer_email = EXCLUDED.customer_email,
                     stripe_session_id = EXCLUDED.stripe_session_id,
                     updated_at = EXCLUDED.updated_at""",
                (tenant_id, plan_id, status, customer_email, stripe_session_id, now),
            )
        return {"tenant_id": tenant_id, "plan_id": plan_id, "status": status, "customer_email": customer_email, "stripe_session_id": stripe_session_id, "updated_at": now}

    def get_subscription(self, tenant_id: str) -> Dict[str, Any]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_subscriptions WHERE tenant_id = %s", (tenant_id,))
            r = cur.fetchone()
        if r is None:
            return {"tenant_id": tenant_id, "plan_id": "free", "status": "none", "customer_email": "", "stripe_session_id": "", "updated_at": 0.0}
        return {"tenant_id": r["tenant_id"], "plan_id": r["plan_id"], "status": r["status"], "customer_email": r["customer_email"], "stripe_session_id": r["stripe_session_id"], "updated_at": float(r["updated_at"])}

    def purge_tenant_data(self, tenant_id: str) -> Dict[str, Any]:
        now = time.time()
        counts: Dict[str, int] = {}
        with self._plan.tenant_cursor(tenant_id) as cur:
            for tbl in ("sf_runs", "sf_usage", "sf_api_keys", "sf_webhooks", "sf_webhook_deliveries", "sf_subscriptions", "sf_tenant_policies"):
                cur.execute(f"DELETE FROM {tbl} WHERE tenant_id = %s", (tenant_id,))
                counts[tbl] = int(cur.rowcount)
        receipt = hashlib.sha256(f"PURGE|{tenant_id}|{now}|{json.dumps(counts, sort_keys=True)}".encode("utf-8")).hexdigest()
        return {"tenant_id": tenant_id, "purged_tables": counts, "purged_at": now, "purge_receipt_sha256": receipt}

    def get_tenant_policy(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_tenant_policies WHERE tenant_id = %s", (tenant_id,))
            r = cur.fetchone()
        if r is None:
            return None
        return {
            "tenant_id": r["tenant_id"],
            "thresholds": json.loads(r["policy_json"]),
            "policy_sha256": r["policy_sha256"],
            "updated_by": r["updated_by"],
            "updated_at": float(r["updated_at"]),
        }

    def set_tenant_policy(self, tenant_id: str, thresholds: Dict[str, Any], updated_by: str = "") -> Dict[str, Any]:
        now = time.time()
        p_json = json.dumps(thresholds, sort_keys=True, separators=(",", ":"))
        p_sha = hashlib.sha256(p_json.encode("utf-8")).hexdigest()
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                """INSERT INTO sf_tenant_policies (tenant_id, policy_json, policy_sha256, updated_by, updated_at)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (tenant_id) DO UPDATE SET
                     policy_json = EXCLUDED.policy_json,
                     policy_sha256 = EXCLUDED.policy_sha256,
                     updated_by = EXCLUDED.updated_by,
                     updated_at = EXCLUDED.updated_at""",
                (tenant_id, p_json, p_sha, updated_by, now),
            )
        return {"tenant_id": tenant_id, "thresholds": thresholds, "policy_sha256": p_sha, "updated_by": updated_by, "updated_at": now}

    def create_password_reset_token(self, email: str, ttl_seconds: int = 900) -> Optional[Dict[str, Any]]:
        clean = email.strip().lower()
        raw_tok = f"rst_{os.urandom(18).hex()}"
        th = hashlib.sha256(raw_tok.encode("utf-8")).hexdigest()
        now = time.time()
        with self._plan.preauth_cursor() as cur:
            cur.execute(
                "SELECT sf_create_password_reset_token(%s, %s, %s, %s) AS created",
                (clean, th, now + ttl_seconds, now),
            )
            r = cur.fetchone()
        if not r or not bool(r["created"]):
            return None
        return {"email": clean, "reset_token": raw_tok, "expires_at": now + ttl_seconds}

    def reset_password_with_token(self, reset_token: str, new_password: str) -> bool:
        if len(new_password) < 8:
            raise ValueError("password_too_short_min_8")
        th = hashlib.sha256(reset_token.strip().encode("utf-8")).hexdigest()
        now = time.time()
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", new_password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        with self._plan.preauth_cursor() as cur:
            cur.execute("SELECT sf_reset_password_with_token(%s, %s, %s, %s) AS ok", (th, now, salt, dk))
            r = cur.fetchone()
        return bool(r and r["ok"])

    def record_webhook_delivery(self, tenant_id: str, webhook_id: str, event_type: str, delivered: bool, status_code: int, attempts: int, error: str = "") -> Dict[str, Any]:
        did = f"dlv_{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "INSERT INTO sf_webhook_deliveries (delivery_id, tenant_id, webhook_id, event_type, delivered, status_code, attempts, error, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (did, tenant_id, webhook_id, event_type, bool(delivered), int(status_code), int(attempts), error[:240], now),
            )
        return {"delivery_id": did, "webhook_id": webhook_id, "event_type": event_type, "delivered": bool(delivered), "status_code": int(status_code), "attempts": int(attempts), "error": error, "created_at": now}

    def list_webhook_deliveries(self, tenant_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "SELECT delivery_id, webhook_id, event_type, delivered, status_code, attempts, error, created_at "
                "FROM sf_webhook_deliveries WHERE tenant_id = %s ORDER BY created_at DESC LIMIT %s",
                (tenant_id, int(limit)),
            )
            rows = cur.fetchall()
        return [
            {"delivery_id": r["delivery_id"], "webhook_id": r["webhook_id"], "event_type": r["event_type"], "delivered": bool(r["delivered"]), "status_code": int(r["status_code"]), "attempts": int(r["attempts"]), "error": r["error"], "created_at": float(r["created_at"])}
            for r in rows
        ]

    def get_webhook_with_secret(self, tenant_id: str, webhook_id: str) -> Optional[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute("SELECT * FROM sf_webhooks WHERE tenant_id = %s AND webhook_id = %s AND active = TRUE", (tenant_id, webhook_id))
            r = cur.fetchone()
        if r is None:
            return None
        return {"webhook_id": r["webhook_id"], "url": r["url"], "secret": r["secret"], "events": json.loads(r["events_json"])}

    def list_org_members(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "SELECT user_id, tenant_id, email, role, tier, created_at FROM sf_users WHERE tenant_id = %s ORDER BY created_at ASC",
                (tenant_id,),
            )
            rows = cur.fetchall()
        return [
            {"user_id": r["user_id"], "tenant_id": r["tenant_id"], "email": r["email"], "role": r["role"], "tier": r["tier"], "created_at": float(r["created_at"])}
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
        with self._plan.tenant_cursor(tenant_id) as cur:
            cur.execute(
                "INSERT INTO sf_org_invites (invite_hash, tenant_id, invited_email, role, invited_by, expires_at, accepted, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, FALSE, %s)",
                (ih, tenant_id, clean, role, invited_by, now + ttl_seconds, now),
            )
        return {"tenant_id": tenant_id, "invited_email": clean, "role": role, "invite_token": raw_tok, "expires_at": now + ttl_seconds}

    def accept_org_invite(self, invite_token: str, password: str) -> Optional[Dict[str, Any]]:
        if len(password) < 8:
            raise ValueError("password_too_short_min_8")
        ih = hashlib.sha256(invite_token.strip().encode("utf-8")).hexdigest()
        now = time.time()
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        try:
            with self._plan.preauth_cursor() as cur:
                cur.execute(
                    "SELECT * FROM sf_accept_org_invite(%s, %s, %s, %s, %s)",
                    (ih, uid, salt, dk, now),
                )
                r = cur.fetchone()
        except Exception as exc:
            if "email_already_registered" in str(exc):
                raise ValueError("email_already_registered") from exc
            raise
        if r is None:
            return None
        return {
            "user_id": r["user_id"],
            "tenant_id": r["tenant_id"],
            "email": r["email"],
            "role": r["role"],
            "tier": r["tier"],
            "created_at": float(r["created_at"]),
        }


class PostgresApprovalGateStore:
    """PostgreSQL 16 RLS-backed four-eyes dual-control approval engine with row locking and SHA-256 certificates."""

    def __init__(
        self,
        database_url: str,
        ensure_schema: bool = False,
        plan: Optional[PostgresRLSConnectionPlan] = None,
        owns_plan: Optional[bool] = None,
    ) -> None:
        self.database_url = database_url
        if ensure_schema:
            ensure_postgres_rls_schema(database_url)
        self._plan = plan or PostgresRLSConnectionPlan(database_url)
        self._owns_plan = (plan is None) if owns_plan is None else bool(owns_plan)

    def close(self) -> None:
        if self._owns_plan:
            self._plan.close()

    def _compute_certificate_sha(self, request_sha: str, votes: List[Dict[str, Any]]) -> str:
        approved_votes = [
            {"approver": v["approver"], "role": v["role"], "vote_sha256": v["vote_sha256"]}
            for v in votes
            if v["decision"] == "approve"
        ]
        body = json.dumps({"request_sha256": request_sha, "approvals": approved_votes}, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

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
        tid = tenant_id.strip()
        p_json = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"))
        req_sha = hashlib.sha256(
            f"{tid}|{action_type.strip()}|{target_resource.strip()}|{req_user}|{p_json}".encode("utf-8")
        ).hexdigest()

        with self._plan.tenant_cursor(tid) as cur:
            cur.execute(
                """
                INSERT INTO sf_approval_requests (
                    request_id, tenant_id, action_type, target_resource, requester, rationale,
                    payload_json, request_sha256, required_approvers, status, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending', %s, %s)
                """,
                (req_id, tid, action_type.strip(), target_resource.strip(), req_user, rationale.strip(), p_json, req_sha, req_count, now, now),
            )
        return self.get_request(req_id, tenant_id=tid)

    def cast_vote(
        self,
        request_id: str,
        approver: str,
        decision: str = "approve",
        role: str = "qa_director",
        comment: str = "",
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not tenant_id or not tenant_id.strip():
            raise ValueError("tenant_id_required")
        tid = tenant_id.strip()
        req_id = request_id.strip()
        app_user = approver.strip().lower()
        dec = decision.strip().lower()
        if dec not in ("approve", "reject"):
            raise ValueError(f"invalid_decision: {decision}")

        now = time.time()
        with self._plan.tenant_cursor(tid) as cur:
            cur.execute(
                "SELECT * FROM sf_approval_requests WHERE request_id = %s AND tenant_id = %s FOR UPDATE",
                (req_id, tid),
            )
            row = cur.fetchone()
            if row is None:
                raise KeyError(f"approval_request_not_found: {req_id}")
            if row["status"] != "pending":
                raise ValueError(f"approval_request_already_{row['status']}")
            if app_user == str(row["requester"]).strip().lower():
                raise PermissionError("self_approval_forbidden")

            cur.execute(
                "SELECT vote_id FROM sf_approval_votes WHERE request_id = %s AND approver = %s",
                (req_id, app_user),
            )
            if cur.fetchone() is not None:
                raise ValueError("duplicate_approver_vote")

            vote_id = f"vot_{uuid.uuid4().hex[:12]}"
            vote_sha = hashlib.sha256(f"{req_id}|{app_user}|{role.strip()}|{dec}|{comment.strip()}|{now}".encode("utf-8")).hexdigest()
            cur.execute(
                """
                INSERT INTO sf_approval_votes (vote_id, request_id, tenant_id, approver, role, decision, comment, vote_sha256, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (vote_id, req_id, tid, app_user, role.strip(), dec, comment.strip(), vote_sha, now),
            )

            cur.execute(
                "SELECT vote_id, request_id, tenant_id, approver, role, decision, comment, vote_sha256, created_at "
                "FROM sf_approval_votes WHERE request_id = %s ORDER BY created_at ASC, seq ASC",
                (req_id,),
            )
            votes = [dict(v) for v in cur.fetchall()]
            new_status = "pending"
            cert_sha = ""
            if dec == "reject":
                new_status = "rejected"
            else:
                approvals_count = sum(1 for v in votes if v["decision"] == "approve")
                if approvals_count >= int(row["required_approvers"]):
                    new_status = "approved"
                    cert_sha = self._compute_certificate_sha(row["request_sha256"], votes)

            cur.execute(
                "UPDATE sf_approval_requests SET status = %s, certificate_sha256 = %s, updated_at = %s WHERE request_id = %s AND tenant_id = %s",
                (new_status, cert_sha, now, req_id, tid),
            )
        return self.get_request(req_id, tenant_id=tid)

    def get_request(self, request_id: str, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        if not tenant_id or not tenant_id.strip():
            raise ValueError("tenant_id_required")
        tid = tenant_id.strip()
        req_id = request_id.strip()
        with self._plan.tenant_cursor(tid) as cur:
            cur.execute("SELECT * FROM sf_approval_requests WHERE request_id = %s AND tenant_id = %s", (req_id, tid))
            row = cur.fetchone()
            if row is None:
                raise KeyError(f"approval_request_not_found: {req_id}")
            cur.execute(
                "SELECT vote_id, request_id, tenant_id, approver, role, decision, comment, vote_sha256, created_at "
                "FROM sf_approval_votes WHERE request_id = %s ORDER BY created_at ASC, seq ASC",
                (req_id,),
            )
            votes = [dict(v) for v in cur.fetchall()]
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
            "created_at": float(row["created_at"]),
            "updated_at": float(row["updated_at"]),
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
        if not tenant_id or not tenant_id.strip():
            raise ValueError("tenant_id_required")
        tid = tenant_id.strip()
        with self._plan.tenant_cursor(tid) as cur:
            cur.execute(
                "SELECT request_id, tenant_id, action_type, target_resource, requester, required_approvers, status, certificate_sha256, created_at "
                "FROM sf_approval_requests WHERE tenant_id = %s ORDER BY created_at DESC LIMIT %s",
                (tid, int(limit)),
            )
            items = [dict(r) for r in cur.fetchall()]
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


def open_tenant_store(sqlite_path: Path, database_url: Optional[str] = None, auto_init: bool = True) -> Dict[str, Any]:
    """Open active storage backend + return backend metadata (auto-detects DATABASE_URL)."""
    url = (database_url if database_url is not None else os.environ.get("DATABASE_URL", "")).strip()
    if url.startswith("postgres://") or url.startswith("postgresql://"):
        plan = PostgresRLSConnectionPlan(url)
        if plan.driver_available():
            if auto_init:
                ensure_postgres_rls_schema(url)
            store = PostgresTenantStore(url, ensure_schema=False, plan=plan, owns_plan=True)
            approvals = PostgresApprovalGateStore(url, ensure_schema=False, plan=plan, owns_plan=False)
            return {
                "store": store,
                "approvals": approvals,
                "backend": "postgresql_rls",
                "postgres_driver_installed": True,
                "rls_policies_sql": build_postgres_rls_policies_sql(),
            }
        store = TenantStore(sqlite_path)
        return {
            "store": store,
            "approvals": ApprovalGateStore(sqlite_path.with_name(sqlite_path.stem + "_approvals.sqlite3")),
            "backend": "sqlite_wal_with_postgres_rls_plan",
            "postgres_driver_installed": False,
            "rls_policies_sql": build_postgres_rls_policies_sql(),
        }
    store = TenantStore(sqlite_path)
    return {
        "store": store,
        "approvals": ApprovalGateStore(sqlite_path.with_name(sqlite_path.stem + "_approvals.sqlite3")),
        "backend": "sqlite_wal",
        "postgres_driver_installed": PostgresRLSConnectionPlan.driver_available(),
        "rls_policies_sql": build_postgres_rls_policies_sql(),
    }
