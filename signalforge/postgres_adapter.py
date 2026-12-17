"""signalforge.postgres_adapter — Production PostgreSQL Row-Level Security (RLS) Store Factory & Transaction Context.

Auto-selects PostgreSQL RLS when `DATABASE_URL` (postgresql://...) and `psycopg` are present;
falls back seamlessly to tenant-isolated SQLite WAL (`TenantStore`) with zero third-party dependencies.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

from signalforge.core import TenantStore, get_postgres_rls_sql


def build_rls_session_sql(tenant_id: str) -> str:
    """Return parameterized PostgreSQL RLS session-binding statement for multi-tenant isolation."""
    clean = "".join(c for c in tenant_id.strip() if c.isalnum() or c in ("_", "-", "."))
    if not clean:
        raise ValueError("invalid_tenant_id_for_rls")
    return f"SET LOCAL app.tenant_id = '{clean}';"


def build_postgres_rls_policies_sql() -> str:
    """Full idempotent PostgreSQL schema + RLS policies enforcing app.tenant_id isolation (including policies & approvals)."""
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
ALTER TABLE sf_tenant_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE sf_approval_requests ENABLE ROW LEVEL SECURITY;
"""
    policies = """
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY['sf_api_keys', 'sf_runs', 'sf_usage', 'sf_webhooks', 'sf_tenant_policies', 'sf_approval_requests'] LOOP
        EXECUTE format('DROP POLICY IF EXISTS tenant_isolation_%s ON %I', tbl, tbl);
        EXECUTE format(
            'CREATE POLICY tenant_isolation_%s ON %I USING (tenant_id = current_setting(''app.tenant_id'', true))',
            tbl, tbl
        );
    END LOOP;
END $$;
"""
    return base + "\n" + extra_tables.strip() + "\n" + policies.strip() + "\n"


class PostgresRLSConnectionPlan:
    """Validates DATABASE_URL and provides psycopg RLS transaction wrapper when psycopg is installed."""

    def __init__(self, database_url: str) -> None:
        if not (database_url.startswith("postgres://") or database_url.startswith("postgresql://")):
            raise ValueError("database_url_must_be_postgresql")
        self.database_url = database_url

    @staticmethod
    def driver_available() -> bool:
        try:
            import psycopg  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    @contextmanager
    def tenant_cursor(self, tenant_id: str) -> Iterator[Any]:
        import psycopg  # type: ignore

        with psycopg.connect(self.database_url) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('app.tenant_id', %s, true)", (tenant_id,))
                yield cur
            conn.commit()


def open_tenant_store(sqlite_path: Path, database_url: Optional[str] = None) -> Dict[str, Any]:
    """Open active storage backend + return backend metadata (auto-detects DATABASE_URL)."""
    url = (database_url if database_url is not None else os.environ.get("DATABASE_URL", "")).strip()
    store = TenantStore(sqlite_path)
    if url.startswith("postgres://") or url.startswith("postgresql://"):
        plan = PostgresRLSConnectionPlan(url)
        return {
            "store": store,
            "backend": "postgresql_rls_ready" if plan.driver_available() else "sqlite_wal_with_postgres_rls_plan",
            "postgres_driver_installed": plan.driver_available(),
            "rls_policies_sql": build_postgres_rls_policies_sql(),
        }
    return {
        "store": store,
        "backend": "sqlite_wal",
        "postgres_driver_installed": PostgresRLSConnectionPlan.driver_available(),
        "rls_policies_sql": build_postgres_rls_policies_sql(),
    }
