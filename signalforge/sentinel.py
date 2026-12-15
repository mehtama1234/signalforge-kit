"""signalforge.sentinel — Autonomous Closed-Loop Regulatory Sentinel (Doctor -> CAPA Incident -> Kill-Switch -> Four-Eyes Approval -> Outbox)."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from signalforge.approvals import ApprovalGateStore
from signalforge.control_plane import evaluate_control_plane_readiness
from signalforge.flags import FeatureFlagStore
from signalforge.incidents import IncidentStore
from signalforge.outbox import EventOutbox


def run_sentinel_cycle(
    data_dir: Path,
    tenant_id: str = "default_tenant",
    findings: Optional[List[Dict[str, Any]]] = None,
    affected_flag_key: str = "",
    webhook_url: str = "",
    actor: str = "autonomous_sentinel",
) -> Dict[str, Any]:
    """Execute one autonomous closed-loop compliance cycle across all SignalForge governance engines."""
    root = Path(data_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)

    readiness = evaluate_control_plane_readiness(root, audit_tenant=tenant_id)
    critical_findings: List[Dict[str, Any]] = []
    for f in (findings or []):
        sev = str(f.get("severity") or "HIGH").upper()
        if sev in ("CRITICAL", "HIGH", "SEV-1", "SEV-2"):
            critical_findings.append(f)

    if int(readiness["readiness_score_100"]) < 80:
        critical_findings.append({
            "source": "control_plane_doctor",
            "severity": "CRITICAL",
            "title": f"Control plane readiness degraded to {readiness['readiness_score_100']}/100 ({readiness['grade']})",
        })

    actions_taken: Dict[str, Any] = {
        "incident_opened": None,
        "capa_created": None,
        "kill_switch_tripped": None,
        "approval_requested": None,
        "outbox_alert_enqueued": None,
    }

    if critical_findings:
        lead_title = str(critical_findings[0].get("title") or "Autonomous Sentinel Critical Finding")

        # 1. Auto-open SEV-1 CAPA Incident
        inc = IncidentStore(root / "fleet_incidents.sqlite3")
        try:
            opened = inc.open_incident(
                title=f"[Sentinel] {lead_title}",
                severity="SEV-1",
                service_slug="autonomous-sentinel",
                commander=actor,
                summary=f"Detected {len(critical_findings)} critical finding(s); automated containment initiated.",
                linked_flag_key=affected_flag_key.strip(),
            )
            capa = inc.add_capa(
                incident_id=opened["incident_id"],
                owner="qa_director",
                action_text=f"Investigate & remediate {lead_title}, then obtain 2-of-2 approval before resuming.",
                due_date="2026-12-31",
            )
            actions_taken["incident_opened"] = opened["incident_id"]
            actions_taken["capa_created"] = capa["capa_id"]
        finally:
            inc.close()

        # 2. Auto-trip Emergency Kill-Switch if a flag key is linked
        if affected_flag_key.strip():
            ff = FeatureFlagStore(root / "fleet_flags.sqlite3")
            try:
                ks = ff.trip_kill_switch(
                    affected_flag_key.strip(),
                    actor=actor,
                    reason=f"Auto-tripped by Sentinel due to {lead_title}",
                )
                actions_taken["kill_switch_tripped"] = ks["flag_key"]
            finally:
                ff.close()

        # 3. Queue Four-Eyes Dual-Control Remediation Approval Request
        ag = ApprovalGateStore(root / "fleet_approvals.sqlite3")
        try:
            apr = ag.request_approval(
                tenant_id=tenant_id,
                action_type="sentinel_remediation_release",
                target_resource=affected_flag_key.strip() or actions_taken["incident_opened"],
                requester=actor,
                payload={"incident_id": actions_taken["incident_opened"], "findings_count": len(critical_findings)},
                required_approvers=2,
                rationale=f"Dual-control sign-off required to clear Sentinel containment for: {lead_title}",
            )
            actions_taken["approval_requested"] = apr["request_id"]
        finally:
            ag.close()

        # 4. Enqueue signed Outbox Alert Webhook (if configured)
        if webhook_url.strip():
            ob = EventOutbox(root / "fleet_outbox.sqlite3")
            try:
                evt = ob.enqueue(
                    tenant_id=tenant_id,
                    event_type="sentinel.containment_triggered",
                    target_url=webhook_url.strip(),
                    payload={
                        "tenant_id": tenant_id,
                        "incident_id": actions_taken["incident_opened"],
                        "approval_request_id": actions_taken["approval_requested"],
                        "kill_switch_tripped": actions_taken["kill_switch_tripped"],
                        "critical_findings_count": len(critical_findings),
                    },
                )
                actions_taken["outbox_alert_enqueued"] = evt["event_id"]
            finally:
                ob.close()

    triggered_count = sum(1 for v in actions_taken.values() if v is not None)
    cycle: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.sentinel_cycle.v1",
        "evaluated_at_epoch": round(time.time(), 3),
        "tenant_id": tenant_id,
        "readiness_score_100": readiness["readiness_score_100"],
        "critical_findings_count": len(critical_findings),
        "containment_triggered": len(critical_findings) > 0,
        "actions_triggered_count": triggered_count,
        "actions": actions_taken,
    }
    cycle["sentinel_cycle_sha256"] = hashlib.sha256(json.dumps(cycle, sort_keys=True).encode("utf-8")).hexdigest()
    return cycle
