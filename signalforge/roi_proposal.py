"""signalforge.roi_proposal — Deterministic Enterprise ROI Model & Branded PDF 1.4 Business-Case Proposal Generator."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from signalforge.billing_ledger import PLAN_PRICING_CENTS
from signalforge.evidence import build_branded_pdf

# Grounded engineering & compliance effort baselines (transparent modeled assumptions)
FRAMEWORK_PREP_HOURS: Dict[str, int] = {
    "soc2-type2": 320,
    "hipaa-baa": 260,
    "eu-ai-act": 380,
    "eu-dora": 300,
    "iso-27001": 340,
    "21-cfr-part-11": 420,
}


def generate_enterprise_proposal(
    org_name: str,
    industry: str = "Regulated MedTech & Healthcare",
    engineers_saved: int = 3,
    frameworks: List[str] | None = None,
    plan_id: str = "enterprise",
    hourly_eng_rate_usd: int = 165,
) -> Dict[str, Any]:
    """Compute a transparent, integer-dollar Build-vs-Buy ROI & Design-Partner Proposal with canonical SHA-256."""
    plan_key = plan_id.strip().lower()
    if plan_key not in PLAN_PRICING_CENTS:
        raise ValueError(f"unknown_plan_id: {plan_id}")

    selected_fw = [f.strip().lower() for f in (frameworks or ["soc2-type2", "hipaa-baa", "21-cfr-part-11"]) if f.strip()]
    eng_cnt = max(1, int(engineers_saved))
    rate = max(50, int(hourly_eng_rate_usd))

    # Assumed baseline: 600 hrs/engineer/yr spent rebuilding auth, audit logs, billing, key rotation, DR, and compliance packs
    platform_build_hours = eng_cnt * 600
    compliance_hours = sum(FRAMEWORK_PREP_HOURS.get(fw, 240) for fw in selected_fw)
    total_hours_saved = platform_build_hours + compliance_hours
    gross_annual_savings_usd = total_hours_saved * rate

    annual_platform_cost_usd = int(round((PLAN_PRICING_CENTS[plan_key]["base_cents"] * 12) / 100.0))
    net_year1_savings_usd = gross_annual_savings_usd - annual_platform_cost_usd
    roi_multiple = round(gross_annual_savings_usd / max(1, annual_platform_cost_usd), 2)
    payback_months = round((annual_platform_cost_usd / max(1, gross_annual_savings_usd)) * 12.0, 2)

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    proposal: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.enterprise_roi_proposal.v1",
        "generated_at_utc": ts,
        "org_name": org_name.strip() or "Enterprise Prospect",
        "industry": industry.strip(),
        "plan_id": plan_key,
        "frameworks": selected_fw,
        "assumptions": {
            "engineers_reallocated": eng_cnt,
            "blended_hourly_rate_usd": rate,
            "modeled_platform_hours_saved": platform_build_hours,
            "modeled_compliance_hours_saved": compliance_hours,
            "truth_in_evidence": "Planning estimate: engineering & audit-prep savings based on standard regulated SaaS build baselines; actual customer savings vary.",
        },
        "financials": {
            "total_hours_saved_yr1": total_hours_saved,
            "gross_annual_savings_usd": gross_annual_savings_usd,
            "annual_subscription_usd": annual_platform_cost_usd,
            "net_year1_savings_usd": net_year1_savings_usd,
            "roi_multiple_x": roi_multiple,
            "payback_months": payback_months,
        },
        "recommended_pilot_milestones": [
            "Week 1: 1-click atomic tenant onboarding (/onboard) + SSO & sovereign region pinning (/residency).",
            "Week 2: Live workload verification + hash-chained 21 CFR Part 11 / SOC 2 evidence dossier export.",
            "Week 3: Governed MCP agent rollout (/agent-guard + /approvals) + executive 8-pillar readiness sign-off (/control-plane).",
        ],
    }
    proposal["proposal_sha256"] = hashlib.sha256(json.dumps(proposal, sort_keys=True).encode("utf-8")).hexdigest()
    return proposal


def export_proposal_pdf(proposal: Dict[str, Any], issuer_name: str = "SignalForge Enterprise Solutions") -> bytes:
    """Render a Signal Desk branded PDF 1.4 Executive ROI & Design-Partner Proposal."""
    fin = proposal["financials"]
    kpi_rows = [
        ("Prospect Organization", str(proposal["org_name"])),
        ("Industry & Plan", f"{proposal['industry']} · {str(proposal['plan_id']).upper()}"),
        ("Frameworks Covered", ", ".join(proposal.get("frameworks", []))),
        ("Yr-1 Hours Saved · Planning estimate", f"{fin['total_hours_saved_yr1']:,} hrs"),
        ("Annual Subscription", f"${fin['annual_subscription_usd']:,} / yr"),
        ("Net Yr-1 Savings / ROI", f"${fin['net_year1_savings_usd']:,} ({fin['roi_multiple_x']}x · {fin['payback_months']} mo payback)"),
    ]
    findings = list(proposal.get("recommended_pilot_milestones", []))
    return build_branded_pdf(
        title=f"{issuer_name} — Executive ROI Proposal",
        subtitle=f"Prepared for {proposal['org_name']} ({proposal['generated_at_utc']})",
        verdict=f"ROI (PLANNING ESTIMATE): {fin['roi_multiple_x']}x · PAYBACK {fin['payback_months']} MO",
        receipt_sha256=str(proposal["proposal_sha256"]),
        kpi_rows=kpi_rows,
        findings=findings,
        charter_note=proposal["assumptions"]["truth_in_evidence"],
    )
