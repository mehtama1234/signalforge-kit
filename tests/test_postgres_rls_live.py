"""Live PostgreSQL 16 Row-Level Security (RLS) Cross-Tenant Isolation & Auth Hardening Verification.

Runs live against PostgreSQL 16 when `DATABASE_URL` is set (e.g. in GitHub Actions CI `postgres:16-alpine` service or local compose).
Always verifies static RLS SQL schema and unauthenticated `POST /api/auth/token` 403 restriction.
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import tempfile
import threading
import uuid
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge import SaaSApp
from signalforge.core import get_postgres_rls_sql
from signalforge.postgres_adapter import (
    PostgresApprovalGateStore,
    PostgresTenantStore,
    build_postgres_rls_policies_sql,
    ensure_postgres_rls_schema,
    open_tenant_store,
)


def _rewrite_dsn_credentials(db_url: str, username: str, password: str) -> str:
    parts = urlsplit(db_url)
    host = parts.hostname or "127.0.0.1"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port = f":{parts.port}" if parts.port else ""
    netloc = f"{quote(username, safe='')}:{quote(password, safe='')}@{host}{port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def _verify_auth_token_restriction() -> None:
    """Permanent regression check: unauthenticated POST /api/auth/token MUST reject arbitrary non-demo tenants with 403."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = SaaSApp(slug="rls-auth-guard", name="RLS Auth Guard", version="1.0.0")
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            # 1. Arbitrary non-demo tenant without auth -> MUST fail closed with 403!
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                conn.request(
                    "POST",
                    "/api/auth/token",
                    body=json.dumps({"tenant_id": "tenant_a", "actor": "attacker@evil.example.com", "role": "founder"}),
                    headers={"Content-Type": "application/json"},
                )
                r1 = conn.getresponse()
                b1 = json.loads(r1.read().decode("utf-8"))
                assert r1.status == 403 and b1.get("error") == "forbidden", f"Expected 403 for tenant_a, got {r1.status}: {b1}"

                # 2. Allowed demo tenant -> 201
                conn.request(
                    "POST",
                    "/api/auth/token",
                    body=json.dumps({"tenant_id": "rls-auth-guard_demo", "actor": "dev@demo.example.com", "role": "founder"}),
                    headers={"Content-Type": "application/json"},
                )
                r2 = conn.getresponse()
                b2 = json.loads(r2.read().decode("utf-8"))
                assert r2.status == 201 and b2.get("token"), f"Expected 201 for demo tenant, got {r2.status}: {b2}"

                # 3. Demo token trying to mint token for tenant_a -> still 403!
                conn.request(
                    "POST",
                    "/api/auth/token",
                    body=json.dumps({"tenant_id": "tenant_a", "actor": "escalate@evil.example.com", "role": "founder"}),
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {b2['token']}"},
                )
                r3 = conn.getresponse()
                r3.read()
                assert r3.status == 403, f"Cross-tenant token mint must return 403, got {r3.status}"
            finally:
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    sql = get_postgres_rls_sql()
    assert "ENABLE ROW LEVEL SECURITY" in sql and "sf_runs" in sql and "sf_api_keys" in sql

    full_sql = build_postgres_rls_policies_sql()
    for token in (
        "FORCE ROW LEVEL SECURITY",
        "sf_app_user",
        "NOBYPASSRLS",
        "sf_lookup_api_key",
        "sf_lookup_org_invite",
        "sf_approval_votes",
    ):
        assert token in full_sql, f"Missing token in RLS SQL: {token}"

    _verify_auth_token_restriction()

    db_url = (os.environ.get("DATABASE_URL") or "").strip()
    if not db_url:
        print("[PASS] PostgreSQL RLS SQL & /api/auth/token 403 guard verified statically (set DATABASE_URL to execute live PostgreSQL 16 RLS isolation test).")
        return 0

    import psycopg  # Optional CI dependency (installed in postgres-rls job)

    ensure_postgres_rls_schema(db_url)

    with psycopg.connect(db_url, autocommit=True) as admin_conn:
        with admin_conn.cursor() as cur:
            cur.execute("DELETE FROM sf_runs WHERE tenant_id IN ('tenant_alpha', 'tenant_beta');")
            cur.execute(
                "INSERT INTO sf_runs (run_id, tenant_id, actor, workflow, arguments_json, result_json, passed, receipt_sha256, prev_receipt_sha256, chain_sha256, created_at) "
                "VALUES ('r_a1', 'tenant_alpha', 'a@alpha.example.com', 'audit', '{}', '{}', true, 'sha_a', 'GENESIS', 'chain_a', 1.0), "
                "       ('r_b1', 'tenant_beta',  'b@beta.example.com',  'audit', '{}', '{}', true, 'sha_b', 'GENESIS', 'chain_b', 2.0);"
            )

    # Connect as non-superuser sf_app_user -> prove SQL-engine-level cross-tenant isolation!
    app_url = _rewrite_dsn_credentials(db_url, "sf_app_user", "sf_app_pass")
    with psycopg.connect(app_url) as app_conn:
        with app_conn.cursor() as cur:
            cur.execute("SELECT current_user, rolbypassrls FROM pg_roles WHERE rolname = current_user;")
            role_row = cur.fetchone()
            assert role_row == ("sf_app_user", False), f"Expected non-bypass sf_app_user, got: {role_row}"

            cur.execute("SET LOCAL app.current_tenant_id = 'tenant_beta';")
            cur.execute("SELECT run_id, tenant_id FROM sf_runs;")
            rows = cur.fetchall()
            assert len(rows) == 1 and rows[0][0] == "r_b1" and rows[0][1] == "tenant_beta", f"RLS breach: {rows}"

            # Also verify app.tenant_id works identically
            cur.execute("SELECT set_config('app.current_tenant_id', '', true);")
            cur.execute("SET LOCAL app.tenant_id = 'tenant_alpha';")
            cur.execute("SELECT run_id, tenant_id FROM sf_runs;")
            rows_a = cur.fetchall()
            assert len(rows_a) == 1 and rows_a[0][0] == "r_a1" and rows_a[0][1] == "tenant_alpha", f"RLS breach: {rows_a}"

    # Verify PostgresTenantStore + PostgresApprovalGateStore via open_tenant_store (including pool close ownership!)
    tag = uuid.uuid4().hex[:8]
    ta, tb = f"rls_a_{tag}", f"rls_b_{tag}"
    opened = open_tenant_store(ROOT / ".tmp_rls_unused.sqlite3", database_url=db_url, auto_init=False)
    store: PostgresTenantStore = opened["store"]
    approvals: PostgresApprovalGateStore = opened["approvals"]
    try:
        hc = store.healthcheck()
        assert hc["backend"] == "postgresql_rls" and hc["rls_tables"] >= 10, f"Unexpected healthcheck: {hc}"

        ua = store.register_user(f"a_{tag}@alpha.io", "AlphaPass!2026", tenant_id=ta)
        assert ua["tenant_id"] == ta
        assert store.authenticate_user(f"a_{tag}@alpha.io", "AlphaPass!2026") is not None

        ka = store.create_api_key(ta, ua["email"], label="RLS Key")
        verified = store.verify_api_key(ka["api_key"])
        assert verified is not None and verified["tenant_id"] == ta

        r1 = store.record_run(ta, ua["email"], "audit", {"n": 1}, {"passed": True}, True)
        r2 = store.record_run(ta, ua["email"], "audit", {"n": 2}, {"passed": True}, True)
        assert r2["prev_receipt_sha256"] == r1["chain_sha256"]
        chain = store.verify_audit_chain(ta)
        assert chain["chain_valid"] is True and chain["entries_verified"] == 2
        assert len(store.list_runs(tb)) == 0

        apr = approvals.request_approval(ta, "release", "gate-v1", f"req_{tag}@alpha.io", required_approvers=2)
        cross_blocked = False
        try:
            approvals.get_request(apr["request_id"], tenant_id=tb)
        except KeyError:
            cross_blocked = True
        assert cross_blocked, "Cross-tenant approval read must fail closed"

        v1 = approvals.cast_vote(apr["request_id"], f"rev1_{tag}@alpha.io", "approve", tenant_id=ta)
        assert v1["status"] == "pending"
        v2 = approvals.cast_vote(apr["request_id"], f"rev2_{tag}@alpha.io", "approve", tenant_id=ta)
        assert v2["status"] == "approved" and len(v2["certificate_sha256"]) == 64
        assert approvals.verify_certificate(apr["request_id"], tenant_id=ta)["certificate_valid"] is True
    finally:
        store.purge_tenant_data(ta)
        store.purge_tenant_data(tb)
        approvals.close()
        store.close()
        assert store._plan._closed is True and len(store._plan._conns) == 0, "Shared Postgres connection pool failed to close on store.close()"
        with psycopg.connect(db_url, autocommit=True) as admin_conn:
            with admin_conn.cursor() as cur:
                cur.execute("DELETE FROM sf_runs WHERE tenant_id IN ('tenant_alpha', 'tenant_beta');")
                cur.execute("DELETE FROM sf_users WHERE tenant_id IN (%s, %s);", (ta, tb))
                cur.execute("DELETE FROM sf_approval_votes WHERE tenant_id IN (%s, %s);", (ta, tb))
                cur.execute("DELETE FROM sf_approval_requests WHERE tenant_id IN (%s, %s);", (ta, tb))

    print("[PASS] Live PostgreSQL 16 Row-Level Security (RLS) verified: non-superuser sf_app_user (rolbypassrls=false), /api/auth/token 403 guard, pool close, SECURITY DEFINER auth, hash-chain & approvals!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
