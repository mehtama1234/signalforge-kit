"""signalforge.migrations — Zero-Dependency Reversible Schema Migration Engine (`upgrade` -> `downgrade` -> `upgrade`)."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MIGRATIONS: List[Tuple[int, str, str, str]] = [
    (
        1,
        "001_core_tenant_tables",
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
        """,
        """
        DROP TABLE IF EXISTS sf_runs;
        DROP TABLE IF EXISTS sf_users;
        """,
    ),
    (
        2,
        "002_tenant_policies_and_webhooks",
        """
        CREATE TABLE IF NOT EXISTS sf_tenant_policies (
            tenant_id TEXT PRIMARY KEY,
            policy_json TEXT NOT NULL,
            policy_sha256 TEXT NOT NULL,
            updated_by TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL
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
        """,
        """
        DROP TABLE IF EXISTS sf_webhooks;
        DROP TABLE IF EXISTS sf_tenant_policies;
        """,
    ),
    (
        3,
        "003_webhook_deliveries_and_org_invites",
        """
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
        """,
        """
        DROP TABLE IF EXISTS sf_org_invites;
        DROP TABLE IF EXISTS sf_webhook_deliveries;
        """,
    ),
]


class SchemaMigrator:
    """Reversible SQLite WAL schema migrator with deterministic version tracking."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sf_schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    def applied_versions(self) -> List[int]:
        rows = self._conn.execute("SELECT version FROM sf_schema_migrations ORDER BY version ASC").fetchall()
        return [int(r["version"]) for r in rows]

    def current_version(self) -> int:
        vers = self.applied_versions()
        return vers[-1] if vers else 0

    def status(self) -> Dict[str, Any]:
        applied = self.applied_versions()
        return {
            "ok": True,
            "db": str(self.db_path),
            "current_version": applied[-1] if applied else 0,
            "applied": applied,
            "available": [m[0] for m in MIGRATIONS],
        }

    def upgrade(self, target: Optional[int] = None) -> Dict[str, Any]:
        max_ver = MIGRATIONS[-1][0] if target is None else int(target)
        applied_set = set(self.applied_versions())
        newly_applied: List[str] = []
        for ver, name, up_sql, _down_sql in MIGRATIONS:
            if ver <= max_ver and ver not in applied_set:
                self._conn.executescript(up_sql)
                self._conn.execute(
                    "INSERT INTO sf_schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                    (ver, name, time.time()),
                )
                self._conn.commit()
                newly_applied.append(name)
        return {"ok": True, "action": "upgrade", "newly_applied": newly_applied, "current_version": self.current_version()}

    def downgrade(self, target: int = 0) -> Dict[str, Any]:
        tgt = max(0, int(target))
        applied_set = set(self.applied_versions())
        rolled_back: List[str] = []
        for ver, name, _up_sql, down_sql in reversed(MIGRATIONS):
            if ver > tgt and ver in applied_set:
                self._conn.executescript(down_sql)
                self._conn.execute("DELETE FROM sf_schema_migrations WHERE version = ?", (ver,))
                self._conn.commit()
                rolled_back.append(name)
        return {"ok": True, "action": "downgrade", "rolled_back": rolled_back, "current_version": self.current_version()}
