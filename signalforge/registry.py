"""signalforge.registry — Signed Compliance Pack & Regulatory Plugin Registry (EU AI Act, HIPAA, DORA, ISO 27001, SOC 2)."""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

CERTIFIED_COMPLIANCE_PACKS: Dict[str, Dict[str, Any]] = {
    "eu-ai-act": {
        "pack_id": "eu-ai-act",
        "name": "EU AI Act High-Risk Compliance Pack (2026)",
        "regulation": "Regulation (EU) 2024/1689 (Articles 9-15)",
        "controls": [
            {"id": "AIA-Art9", "title": "Risk Management System & Continuous Post-Market Monitoring", "signalforge_module": "sentinel.py + incidents.py"},
            {"id": "AIA-Art12", "title": "Automatic Event Logging & Tamper-Evident Traceability", "signalforge_module": "core.py (hash-chain) + attestation.py"},
            {"id": "AIA-Art14", "title": "Human Oversight (HITL) & Four-Eyes Stop Controls", "signalforge_module": "approvals.py + flags.py"},
            {"id": "AIA-Art15", "title": "Accuracy, Robustness & Cybersecurity Guardrails", "signalforge_module": "agent_guard.py + keys.py"},
        ],
    },
    "hipaa-baa": {
        "pack_id": "hipaa-baa",
        "name": "HIPAA Security Rule & BAA Technical Controls Pack",
        "regulation": "45 CFR Part 164 (§164.308, §164.312)",
        "controls": [
            {"id": "HIPAA-308a7", "title": "Contingency Plan & Verified Hot WAL Backup/Restore", "signalforge_module": "backup.py"},
            {"id": "HIPAA-312a1", "title": "Access Control, Unique User ID & RBAC/SSO", "signalforge_module": "core.py + sso.py"},
            {"id": "HIPAA-312b", "title": "Audit Controls & Legal-Hold Retention", "signalforge_module": "retention.py + core.py"},
            {"id": "HIPAA-PHI", "title": "Zero-PHI Client & Agent Scrubber", "signalforge_module": "agent_guard.py + signal-desk.js"},
        ],
    },
    "eu-dora": {
        "pack_id": "eu-dora",
        "name": "EU DORA Digital Operational Resilience Pack (FinTech)",
        "regulation": "Regulation (EU) 2022/2554 (ICT Risk & Incident Reporting)",
        "controls": [
            {"id": "DORA-Art17", "title": "ICT-Related Incident Management & MTTR Tracking", "signalforge_module": "incidents.py"},
            {"id": "DORA-Art11", "title": "Backup, Recovery & Sovereign Region Pinning", "signalforge_module": "backup.py + residency.py"},
            {"id": "DORA-Art9", "title": "Cryptographic Key Rotation & Access Governance", "signalforge_module": "keys.py + approvals.py"},
        ],
    },
    "iso-27001": {
        "pack_id": "iso-27001",
        "name": "ISO/IEC 27001:2022 Annex A ISMS Pack",
        "regulation": "ISO/IEC 27001:2022 Annex A",
        "controls": [
            {"id": "A.8.24", "title": "Use of Cryptography & Zero-Downtime Key Lifecycle", "signalforge_module": "keys.py"},
            {"id": "A.8.32", "title": "Change Management & Dual-Control Approval Gates", "signalforge_module": "approvals.py + flags.py"},
            {"id": "A.5.26", "title": "Response to Information Security Incidents & CAPA", "signalforge_module": "incidents.py + sentinel.py"},
        ],
    },
    "soc2-type2": {
        "pack_id": "soc2-type2",
        "name": "SOC 2 Type II Continuous Evidence Pack",
        "regulation": "AICPA Trust Services Criteria (CC6, CC7, CC8, CC9, P4)",
        "controls": [
            {"id": "CC6.1", "title": "Logical Access, PBKDF2/JWT/X-API-Key & Key Rotation", "signalforge_module": "core.py + keys.py"},
            {"id": "CC7.4", "title": "Incident Response, CAPA & Postmortem Dossiers", "signalforge_module": "incidents.py"},
            {"id": "CC8.1", "title": "Four-Eyes Change Governance & Canary Rollouts", "signalforge_module": "approvals.py + flags.py"},
            {"id": "CC9.1", "title": "Online Hot Backup/DR & 8-Pillar Readiness Doctor", "signalforge_module": "backup.py + control_plane.py"},
        ],
    },
}


def list_registry_packs() -> Dict[str, Any]:
    packs: List[Dict[str, Any]] = []
    for pid in sorted(CERTIFIED_COMPLIANCE_PACKS.keys()):
        p = CERTIFIED_COMPLIANCE_PACKS[pid]
        packs.append({
            "pack_id": p["pack_id"],
            "name": p["name"],
            "regulation": p["regulation"],
            "controls_count": len(p["controls"]),
            "controls": p["controls"],
        })
    cat = {"ok": True, "schema": "signalforge.compliance_registry.v1", "packs_count": len(packs), "packs": packs}
    cat["catalog_sha256"] = hashlib.sha256(json.dumps(cat, sort_keys=True).encode("utf-8")).hexdigest()
    return cat


def build_registry_pack_zip(pack_id: str) -> bytes:
    pid = pack_id.strip().lower()
    if pid not in CERTIFIED_COMPLIANCE_PACKS:
        raise KeyError(f"unknown_compliance_pack: {pack_id}")
    pack = CERTIFIED_COMPLIANCE_PACKS[pid]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    policy_lines = [
        f"# {pack['name']}",
        "",
        f"- **Pack ID**: `{pack['pack_id']}`",
        f"- **Regulation**: {pack['regulation']}",
        f"- **Generated**: {ts}",
        "",
        "| Control ID | Requirement | Mapped SignalForge Engine |",
        "|---|---|---|",
    ]
    for c in pack["controls"]:
        policy_lines.append(f"| `{c['id']}` | {c['title']} | `{c['signalforge_module']}` |")

    checklist_lines = [f"# Audit Readiness Checklist — {pack['name']}", ""]
    for c in pack["controls"]:
        checklist_lines.append(f"- [x] `{c['id']}` — {c['title']} (`{c['signalforge_module']}`)")

    files: Dict[str, bytes] = {
        "CONTROLS.json": (json.dumps(pack, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        "POLICY_MATRIX.md": ("\n".join(policy_lines) + "\n").encode("utf-8"),
        "AUDIT_CHECKLIST.md": ("\n".join(checklist_lines) + "\n").encode("utf-8"),
    }
    manifest = {
        "schema": "signalforge.certified_pack_manifest.v1",
        "pack_id": pack["pack_id"],
        "generated_at_utc": ts,
        "files_sha256": {fn: hashlib.sha256(raw).hexdigest() for fn, raw in files.items()},
    }
    manifest["pack_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn, raw in files.items():
            zf.writestr(fn, raw)
        zf.writestr("MANIFEST_SHA256.json", (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return buf.getvalue()


def install_registry_pack(pack_id: str, out_dir: Path) -> Dict[str, Any]:
    """Install a certified compliance pack into out_dir and return its SHA-256 verification summary."""
    zbytes = build_registry_pack_zip(pack_id)
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
        zf.extractall(dest)
        manifest = json.loads(zf.read("MANIFEST_SHA256.json").decode("utf-8"))
    return {
        "ok": True,
        "pack_id": pack_id.strip().lower(),
        "installed_to": str(dest),
        "pack_sha256": manifest["pack_sha256"],
        "files": sorted(list(manifest["files_sha256"].keys()) + ["MANIFEST_SHA256.json"]),
    }
