"""signalforge.packs — Plug-and-Play Vertical Domain Pack Registry for Any SignalForge SaaSApp."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from signalforge.core import TenantStore
from signalforge.evidence import parse_csv_rows

DOMAIN_PACKS: Dict[str, Dict[str, Any]] = {
    "medtech-fda-524b": {
        "name": "MedTech FDA Section 524B Cybersecurity Pack",
        "vertical": "MedTech / BCI",
        "route": "/api/packs/fda-524b/check",
        "summary": "Verify device SBOM & unpatched critical CVE zero-tolerance gate (FDA 524B).",
    },
    "clinical-edf-qc": {
        "name": "Clinical Neural Signal QC Pack",
        "vertical": "Clinical Neurophysiology",
        "route": "/api/packs/clinical-qc/check",
        "summary": "Verify multi-channel recording usable-channel rate >= 85% and impedance ceiling.",
    },
    "fintech-claims-audit": {
        "name": "FinTech & Healthcare Claims Audit Pack",
        "vertical": "FinTech / Payer Ops",
        "route": "/api/packs/claims-audit/check",
        "summary": "Verify claims batch denial rate <= 20% and positive net realization.",
    },
    "robotics-iso-10218": {
        "name": "Robotics ISO 10218 / 15066 Safety Pack",
        "vertical": "Robotics / Surgical Automation",
        "route": "/api/packs/robotics-safety/check",
        "summary": "Verify collaborative torque limit <= 50 N and E-stop latency <= 25 ms.",
    },
}


def list_domain_packs() -> List[Dict[str, Any]]:
    return [{"id": k, **v} for k, v in DOMAIN_PACKS.items()]


def install_domain_pack(app: Any, pack_id: str) -> Dict[str, Any]:
    """Attach a reusable vertical Domain Pack route onto any SignalForge SaaSApp (auto-exposed on OpenAPI & MCP!)."""
    if pack_id not in DOMAIN_PACKS:
        raise ValueError(f"unknown_domain_pack: {pack_id}")
    meta = DOMAIN_PACKS[pack_id]
    route_path = meta["route"]

    if pack_id == "medtech-fda-524b":
        @app.route("POST", route_path, summary=meta["summary"])
        def _fda_524b(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
            cves = int(body.get("critical_unpatched_cves", 0))
            sbom_comps = int(body.get("sbom_component_count", 12))
            passed = cves == 0 and sbom_comps > 0
            res = {"pack": pack_id, "critical_unpatched_cves": cves, "sbom_component_count": sbom_comps, "passed": passed}
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), f"pack_{pack_id}", body, res, passed)
            return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "result": res}

    elif pack_id == "clinical-edf-qc":
        @app.route("POST", route_path, summary=meta["summary"])
        def _clinical_qc(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
            usable = float(body.get("usable_channels_pct", 96.0))
            imp = float(body.get("max_impedance_kohm", 42.0))
            passed = usable >= 85.0 and imp <= 150.0
            res = {"pack": pack_id, "usable_channels_pct": usable, "max_impedance_kohm": imp, "passed": passed}
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), f"pack_{pack_id}", body, res, passed)
            return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "result": res}

    elif pack_id == "fintech-claims-audit":
        @app.route("POST", route_path, summary=meta["summary"])
        def _claims(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
            if body.get("csv_text"):
                rows = parse_csv_rows(str(body["csv_text"]))
                denied = sum(1 for r in rows if "den" in (r.get("status") or "").lower())
                denial_pct = round(100.0 * denied / max(1, len(rows)), 2)
            else:
                denial_pct = float(body.get("denial_rate_pct", 11.5))
            passed = denial_pct <= 20.0
            res = {"pack": pack_id, "denial_rate_pct": denial_pct, "passed": passed}
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), f"pack_{pack_id}", body, res, passed)
            return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "result": res}

    elif pack_id == "robotics-iso-10218":
        @app.route("POST", route_path, summary=meta["summary"])
        def _robotics(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
            force_n = float(body.get("peak_contact_force_n", 32.0))
            estop_ms = float(body.get("estop_latency_ms", 12.0))
            passed = force_n <= 50.0 and estop_ms <= 25.0
            res = {"pack": pack_id, "peak_contact_force_n": force_n, "estop_latency_ms": estop_ms, "passed": passed}
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), f"pack_{pack_id}", body, res, passed)
            return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "result": res}

    return {"installed": True, "pack_id": pack_id, **meta}
