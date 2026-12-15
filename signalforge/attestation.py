"""signalforge.attestation — Universal Cryptographic ZIP/Manifest Verifier & Master Platform Attestation Snapshot."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from signalforge.control_plane import evaluate_control_plane_readiness
from signalforge.keys import KeyRing


def verify_signed_zip_bytes(zip_bytes: bytes) -> Dict[str, Any]:
    """Independently verify any SignalForge signed ZIP (dossier, compliance pack, welcome kit, backup, or retention archive)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except Exception as exc:
        return {"ok": False, "verified": False, "verdict": "INVALID_ZIP", "error": str(exc)}

    with zf:
        names = set(zf.namelist())

        # Case 1: Backup archive (BACKUP_MANIFEST_SHA256.json + snapshot.sqlite3)
        if "BACKUP_MANIFEST_SHA256.json" in names:
            manifest = json.loads(zf.read("BACKUP_MANIFEST_SHA256.json").decode("utf-8"))
            if "snapshot.sqlite3" not in names:
                return {"ok": True, "verified": False, "verdict": "TAMPER_DETECTED", "schema": manifest.get("schema"), "reason": "missing_snapshot_sqlite3"}
            actual = hashlib.sha256(zf.read("snapshot.sqlite3")).hexdigest()
            expected = str(manifest.get("snapshot_sha256") or "")
            valid = bool(expected) and hmac.compare_digest(actual, expected)
            return {
                "ok": True,
                "verified": valid,
                "verdict": "VERIFIED" if valid else "TAMPER_DETECTED",
                "schema": manifest.get("schema", "signalforge.dr_backup_manifest.v1"),
                "files_checked": 1,
                "mismatches": [] if valid else [{"file": "snapshot.sqlite3", "expected": expected, "actual": actual}],
            }

        # Case 2: Retention cold archive (RETENTION_ARCHIVE_MANIFEST_SHA256.json + archived_runs.json)
        if "RETENTION_ARCHIVE_MANIFEST_SHA256.json" in names:
            manifest = json.loads(zf.read("RETENTION_ARCHIVE_MANIFEST_SHA256.json").decode("utf-8"))
            if "archived_runs.json" not in names:
                return {"ok": True, "verified": False, "verdict": "TAMPER_DETECTED", "schema": manifest.get("schema"), "reason": "missing_archived_runs_json"}
            actual = hashlib.sha256(zf.read("archived_runs.json")).hexdigest()
            expected = str(manifest.get("archived_runs_sha256") or "")
            valid = bool(expected) and hmac.compare_digest(actual, expected)
            return {
                "ok": True,
                "verified": valid,
                "verdict": "VERIFIED" if valid else "TAMPER_DETECTED",
                "schema": manifest.get("schema", "signalforge.retention_archive_manifest.v1"),
                "files_checked": 1,
                "mismatches": [] if valid else [{"file": "archived_runs.json", "expected": expected, "actual": actual}],
            }

        # Case 3: General SignalForge signed dossier / welcome kit / compliance pack (MANIFEST_SHA256.json)
        if "MANIFEST_SHA256.json" in names:
            manifest = json.loads(zf.read("MANIFEST_SHA256.json").decode("utf-8"))
            files_map = manifest.get("files_sha256") or {}
            if not isinstance(files_map, dict) or not files_map:
                return {"ok": True, "verified": False, "verdict": "TAMPER_DETECTED", "reason": "empty_files_sha256"}
            mismatches: List[Dict[str, str]] = []
            for fname, expected in files_map.items():
                if fname not in names:
                    mismatches.append({"file": fname, "expected": str(expected), "actual": "MISSING"})
                    continue
                actual = hashlib.sha256(zf.read(fname)).hexdigest()
                if not hmac.compare_digest(actual, str(expected)):
                    mismatches.append({"file": fname, "expected": str(expected), "actual": actual})
            valid = len(mismatches) == 0
            return {
                "ok": True,
                "verified": valid,
                "verdict": "VERIFIED" if valid else "TAMPER_DETECTED",
                "schema": manifest.get("schema", "signalforge.manifest.v1"),
                "files_checked": len(files_map),
                "mismatches": mismatches,
            }

    return {"ok": True, "verified": False, "verdict": "UNRECOGNIZED_ARCHIVE", "reason": "no_signalforge_manifest_found"}


def verify_signed_zip(zip_path: Path) -> Dict[str, Any]:
    p = Path(zip_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"zip_not_found: {p}")
    res = verify_signed_zip_bytes(p.read_bytes())
    res["zip_path"] = str(p)
    return res


def generate_master_attestation(data_dir: Path, audit_tenant: str = "default_tenant") -> Dict[str, Any]:
    """Emit a unified cross-subsystem cryptographic attestation snapshot for auditors & CI release gates."""
    root = Path(data_dir).resolve()
    readiness = evaluate_control_plane_readiness(root, audit_tenant=audit_tenant)
    kr = KeyRing(root / "fleet_keyring.sqlite3")
    try:
        jwks = kr.public_jwks_metadata()
    finally:
        kr.close()

    master: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.master_attestation.v1",
        "generated_at_epoch": round(time.time(), 3),
        "readiness_score_100": readiness["readiness_score_100"],
        "grade": readiness["grade"],
        "readiness_sha256": readiness["readiness_sha256"],
        "active_signing_kids": jwks["active_kids"],
        "pillars_passed": readiness["pillars_passed"],
        "pillars_total": readiness["pillars_total"],
        "checks": readiness["checks"],
    }
    master["master_attestation_sha256"] = hashlib.sha256(json.dumps(master, sort_keys=True).encode("utf-8")).hexdigest()
    return master
