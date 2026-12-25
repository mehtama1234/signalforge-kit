"""signalforge.sandbox — 1-Command 7-Stage End-to-End Ephemeral Enterprise Scenario Proof Runner."""
from __future__ import annotations

import hashlib
import json
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

from signalforge.agent_guard import AgentPolicyGuard
from signalforge.approvals import ApprovalGateStore
from signalforge.attestation import verify_signed_zip
from signalforge.backup import create_verified_backup
from signalforge.federation import FederationLedger
from signalforge.flags import FeatureFlagStore
from signalforge.onboarding import provision_enterprise_tenant
from signalforge.residency import DataResidencyRouter
from signalforge.sentinel import run_sentinel_cycle


def run_ephemeral_sandbox_scenario(org_name: str = "Aurora MedTech EU", region: str = "eu-central-1") -> Dict[str, Any]:
    """Execute a complete 7-stage regulated SaaS scenario in an isolated temporary directory (zero prod mutation)."""
    t0 = time.perf_counter()
    stages: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp) / "sandbox_data"
        root.mkdir(parents=True, exist_ok=True)
        audit_db = root / "fleet_audit.sqlite3"
        welcome_zip = root / "welcome_kit.zip"

        # Stage 1: Atomic Enterprise Tenant Onboarding
        onb = provision_enterprise_tenant(
            audit_db,
            org_name=org_name,
            admin_email="ciso@aurora-med.eu",
            plan_id="enterprise",
            enable_legal_hold=True,
            out_zip=welcome_zip,
        )
        tid = onb["tenant_id"]
        stages.append({"stage": 1, "name": "Atomic Enterprise Onboarding", "passed": onb["ok"] and onb["audit_chain_valid"], "detail": f"tenant_id={tid}, receipt={onb['onboarding_receipt_sha256'][:16]}..."})

        # Stage 2: Sovereign Data Residency Pinning & Cross-Border Block
        dr = DataResidencyRouter(root / "fleet_residency.sqlite3")
        try:
            dr.assign_tenant_region(tid, region, framework="GDPR_EU_MDR", cross_border_export_allowed=False)
            in_reg = dr.validate_operation(tid, region, operation="write")
            cross_blk = dr.validate_operation(tid, "us-east-1" if region != "us-east-1" else "eu-central-1", operation="export")
        finally:
            dr.close()
        stages.append({"stage": 2, "name": "Multi-Region Data Sovereignty", "passed": in_reg["allowed"] and (not cross_blk["allowed"]), "detail": f"pinned={region}, cross_border_blocked={cross_blk['deny_reason']}"})

        # Stage 3: Governed AI Agent Call + PII/PHI Scrubbing
        ag = AgentPolicyGuard(root / "fleet_agent_guard.sqlite3")
        try:
            ag.set_policy("sandbox_copilot", tenant_id=tid, allowed_tools=["sbom_audit"], max_cost_cents_per_window=200)
            g_ok = ag.authorize_and_record("sandbox_copilot", "sbom_audit", arguments={"patient_name": "Test Patient", "ssn": "123-45-6789"}, estimated_cost_cents=25)
            g_blk = ag.authorize_and_record("sandbox_copilot", "purge_tenant", arguments={}, estimated_cost_cents=5)
        finally:
            ag.close()
        stages.append({"stage": 3, "name": "AI Agent Guardrails & PII Scrubber", "passed": g_ok["allowed"] and g_ok["pii_redactions"] >= 2 and (not g_blk["allowed"]), "detail": f"pii_redactions={g_ok['pii_redactions']}, blocked_tool={g_blk['deny_reason']}"})

        # Stage 4: Autonomous Sentinel Containment Drill
        ff = FeatureFlagStore(root / "fleet_flags.sqlite3")
        try:
            ff.set_flag("firmware_ota_v2", enabled=True, rollout_pct=50)
        finally:
            ff.close()
        sen = run_sentinel_cycle(
            root,
            tenant_id=tid,
            findings=[{"severity": "CRITICAL", "title": "CISA KEV CVE-2021-36476 in mbedTLS 2.16.0"}],
            affected_flag_key="firmware_ota_v2",
            webhook_url="http://127.0.0.1:9999/hook",
        )
        stages.append({"stage": 4, "name": "Autonomous Sentinel Containment", "passed": sen["containment_triggered"] and sen["actions_triggered_count"] == 5, "detail": f"incident={sen['actions']['incident_opened']}, kill_switch={sen['actions']['kill_switch_tripped']}"})

        # Stage 5: Four-Eyes Dual-Control Remediation Approval
        apr_store = ApprovalGateStore(root / "fleet_approvals.sqlite3")
        try:
            apr_id = sen["actions"]["approval_requested"]
            apr_store.cast_vote(apr_id, "qa_director@aurora-med.eu", decision="approve", role="qa_director")
            apr_store.cast_vote(apr_id, "ciso@aurora-med.eu", decision="approve", role="ciso")
            cert = apr_store.verify_certificate(apr_id)
        finally:
            apr_store.close()
        stages.append({"stage": 5, "name": "Four-Eyes Dual-Control Approval", "passed": bool(cert["certificate_valid"]), "detail": f"request_id={apr_id}, quorum={cert['approvals_received']}/{cert['required_approvers']}"})

        # Stage 6: Zero-Trust Cross-Org Federated Evidence Exchange
        fl = FederationLedger(root / "fleet_federation.sqlite3")
        try:
            fl.register_peer("peer_notified_body", "TUV EU Notified Body", allowed_scopes=["compliance_receipt"])
            env = fl.issue_envelope("peer_notified_body", org_name, "compliance_receipt", cert["certificate_sha256"])
            f_vfy = fl.verify_envelope(env["envelope"], env["signature_hmac_sha256"])
        finally:
            fl.close()
        stages.append({"stage": 6, "name": "Zero-Trust Federated Exchange", "passed": bool(f_vfy["verified"]), "detail": f"peer={f_vfy['org_name']}, verified={f_vfy['verified']}"})

        # Stage 7: Online Hot WAL Backup & Universal SHA-256 Attestation
        bk_zip = root / "dr_backup.zip"
        create_verified_backup(audit_db, bk_zip)
        v_bk = verify_signed_zip(bk_zip)
        v_wk = verify_signed_zip(welcome_zip)
        stages.append({"stage": 7, "name": "Hot WAL Backup & Universal Attestation", "passed": v_bk["verified"] and v_wk["verified"], "detail": f"backup={v_bk['verdict']}, welcome_kit={v_wk['verdict']}"})

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    all_ok = all(s["passed"] for s in stages)
    result: Dict[str, Any] = {
        "ok": all_ok,
        "schema": "signalforge.sandbox_scenario.v1",
        "verdict": "ALL_7_STAGES_VERIFIED" if all_ok else "STAGE_FAILURE",
        "org_name": org_name,
        "region": region,
        "elapsed_ms": elapsed_ms,
        "stages_passed": sum(1 for s in stages if s["passed"]),
        "stages_total": len(stages),
        "stages": stages,
    }
    result["scenario_sha256"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode("utf-8")).hexdigest()
    return result
