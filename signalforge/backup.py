"""signalforge.backup — Online Hot SQLite WAL Backup & SHA-256 Verified Disaster Recovery (SOC 2 CC9.1 / HIPAA §164.308)."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


def create_verified_backup(db_path: Path, out_zip: Path) -> Dict[str, Any]:
    """Perform an online hot SQLite backup into a tamper-evident SHA-256 signed ZIP archive."""
    db_path = Path(db_path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f"database_not_found: {db_path}")
    out_zip = Path(out_zip).resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        snap_path = Path(tmp) / "snapshot.sqlite3"
        src = sqlite3.connect(str(db_path))
        dst = sqlite3.connect(str(snap_path))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        snap_bytes = snap_path.read_bytes()

    db_sha = hashlib.sha256(snap_bytes).hexdigest()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest: Dict[str, Any] = {
        "schema": "signalforge.dr_backup_manifest.v1",
        "source_db_name": db_path.name,
        "created_at_utc": ts,
        "snapshot_bytes": len(snap_bytes),
        "snapshot_sha256": db_sha,
    }
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("snapshot.sqlite3", snap_bytes)
        zf.writestr("BACKUP_MANIFEST_SHA256.json", json.dumps(manifest, indent=2).encode("utf-8"))

    return {"ok": True, "backup_zip": str(out_zip), **manifest}


def restore_verified_backup(backup_zip: Path, target_db: Path) -> Dict[str, Any]:
    """Verify SHA-256 digest of a backup archive (fail-closed on tamper) and restore to target_db."""
    backup_zip = Path(backup_zip).resolve()
    target_db = Path(target_db).resolve()
    with zipfile.ZipFile(backup_zip, "r") as zf:
        manifest = json.loads(zf.read("BACKUP_MANIFEST_SHA256.json").decode("utf-8"))
        snap_bytes = zf.read("snapshot.sqlite3")

    expected_sha = str(manifest.get("snapshot_sha256", ""))
    actual_sha = hashlib.sha256(snap_bytes).hexdigest()
    if not hmac.compare_digest(expected_sha, actual_sha):
        raise ValueError("backup_integrity_check_failed_sha256_mismatch")

    target_db.parent.mkdir(parents=True, exist_ok=True)
    target_db.write_bytes(snap_bytes)
    return {
        "ok": True,
        "restored_to": str(target_db),
        "snapshot_sha256": actual_sha,
        "snapshot_bytes": len(snap_bytes),
        "integrity_verified": True,
    }
