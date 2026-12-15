"""signalforge.retention — Cryptographic Legal-Hold & Automated Retention Archival Engine (SOC 2 P4.2 / 21 CFR Part 11)."""
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def _open_conn(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sf_legal_holds (
            tenant_id TEXT PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            reason TEXT NOT NULL DEFAULT '',
            actor TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sf_retention_tombstones (
            tombstone_id TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            archived_count INTEGER NOT NULL,
            pruned_count INTEGER NOT NULL,
            archive_zip TEXT NOT NULL,
            archive_sha256 TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        """
    )
    conn.commit()
    return conn


def set_legal_hold(db_path: Path, tenant_id: str, enabled: bool, reason: str, actor: str = "compliance_officer") -> Dict[str, Any]:
    """Enable or disable a fail-closed legal hold for a tenant."""
    now = time.time()
    conn = _open_conn(db_path)
    try:
        conn.execute(
            """
            INSERT INTO sf_legal_holds (tenant_id, enabled, reason, actor, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(tenant_id) DO UPDATE SET
                enabled = excluded.enabled,
                reason = excluded.reason,
                actor = excluded.actor,
                updated_at = excluded.updated_at
            """,
            (tenant_id, 1 if enabled else 0, reason.strip(), actor.strip(), now),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "ok": True,
        "tenant_id": tenant_id,
        "legal_hold_active": bool(enabled),
        "reason": reason.strip(),
        "actor": actor.strip(),
        "updated_at": now,
    }


def get_legal_hold(db_path: Path, tenant_id: str) -> Dict[str, Any]:
    """Check whether a tenant currently has an active legal hold."""
    conn = _open_conn(db_path)
    try:
        row = conn.execute("SELECT * FROM sf_legal_holds WHERE tenant_id = ?", (tenant_id,)).fetchone()
    finally:
        conn.close()
    if row is None:
        return {"tenant_id": tenant_id, "legal_hold_active": False, "reason": "", "actor": "", "updated_at": None}
    return {
        "tenant_id": tenant_id,
        "legal_hold_active": bool(row["enabled"]),
        "reason": row["reason"],
        "actor": row["actor"],
        "updated_at": row["updated_at"],
    }


def run_retention_sweep(db_path: Path, tenant_id: str, max_age_days: float, archive_dir: Path) -> Dict[str, Any]:
    """Archive expired tenant runs into a SHA-256 verified cold-archive ZIP, then prune safely. Fails closed under legal hold."""
    hold = get_legal_hold(db_path, tenant_id)
    if hold["legal_hold_active"]:
        raise PermissionError(f"tenant_under_legal_hold: {tenant_id} ({hold['reason']})")

    cutoff = time.time() - (float(max_age_days) * 86400.0)
    archive_dir = Path(archive_dir).resolve()
    archive_dir.mkdir(parents=True, exist_ok=True)

    conn = _open_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM sf_runs WHERE tenant_id = ? AND created_at <= ? ORDER BY created_at ASC, rowid ASC",
            (tenant_id, cutoff),
        ).fetchall()
        records: List[Dict[str, Any]] = [dict(r) for r in rows]
        if not records:
            return {
                "ok": True,
                "tenant_id": tenant_id,
                "archived_count": 0,
                "pruned_count": 0,
                "archive_zip": None,
                "archive_sha256": None,
            }

        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive_zip = archive_dir / f"retention_{tenant_id}_{ts}_{uuid.uuid4().hex[:6]}.zip"
        payload_bytes = json.dumps(records, indent=2, sort_keys=True).encode("utf-8")
        payload_sha = hashlib.sha256(payload_bytes).hexdigest()
        manifest = {
            "schema": "signalforge.retention_archive_manifest.v1",
            "tenant_id": tenant_id,
            "created_at_utc": ts,
            "max_age_days": float(max_age_days),
            "record_count": len(records),
            "archived_runs_sha256": payload_sha,
        }
        manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

        with zipfile.ZipFile(archive_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("archived_runs.json", payload_bytes)
            zf.writestr("RETENTION_ARCHIVE_MANIFEST_SHA256.json", json.dumps(manifest, indent=2).encode("utf-8"))

        # Fail-closed read-back verification before pruning any rows from the live database
        with zipfile.ZipFile(archive_zip, "r") as zf:
            verify_bytes = zf.read("archived_runs.json")
            verify_manifest = json.loads(zf.read("RETENTION_ARCHIVE_MANIFEST_SHA256.json").decode("utf-8"))
        if not hmac.compare_digest(hashlib.sha256(verify_bytes).hexdigest(), verify_manifest["archived_runs_sha256"]):
            raise RuntimeError("retention_archive_verification_failed")

        run_ids = [r["run_id"] for r in records]
        placeholders = ",".join("?" for _ in run_ids)
        conn.execute(f"DELETE FROM sf_runs WHERE tenant_id = ? AND run_id IN ({placeholders})", [tenant_id, *run_ids])
        tombstone_id = f"tomb_{uuid.uuid4().hex[:12]}"
        conn.execute(
            """
            INSERT INTO sf_retention_tombstones (tombstone_id, tenant_id, archived_count, pruned_count, archive_zip, archive_sha256, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (tombstone_id, tenant_id, len(records), len(run_ids), str(archive_zip), payload_sha, time.time()),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "tombstone_id": tombstone_id,
        "tenant_id": tenant_id,
        "archived_count": len(records),
        "pruned_count": len(run_ids),
        "archive_zip": str(archive_zip),
        "archive_sha256": payload_sha,
    }
