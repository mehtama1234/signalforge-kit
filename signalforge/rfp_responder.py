"""signalforge.rfp_responder — Grounded Enterprise Security Questionnaire (SIG/CAIQ) Auto-Responder & Signed Evidence Binder."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

VERIFIED_CONTROL_KB: List[Dict[str, Any]] = [
    {
        "control_id": "AUTH-01",
        "keywords": ["password", "mfa", "sso", "oidc", "authentication", "rbac", "api key", "jwt"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Salted 120,000-iteration PBKDF2-HMAC-SHA256 authentication, HS256 JWT with zero-downtime kid rotation, SHA-256 hashed revocable X-API-Key tokens, Enterprise SSO/OIDC JIT provisioning, and strict RBAC enforcement.",
        "evidence_module": "signalforge/core.py + signalforge/sso.py + signalforge/keys.py",
        "live_endpoint": "/.well-known/signalforge-jwks.json",
    },
    {
        "control_id": "AUDIT-02",
        "keywords": ["audit", "part 11", "tamper", "hash chain", "immutable", "logging", "traceability"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Every run is recorded in an append-only cryptographic hash-chained ledger (prev_receipt_sha256 -> chain_sha256) with on-demand tamper & insider-deletion verification and universal ZIP SHA-256 attestation.",
        "evidence_module": "signalforge/core.py + signalforge/attestation.py",
        "live_endpoint": "/compliance · /attestation",
    },
    {
        "control_id": "DATA-03",
        "keywords": ["residency", "sovereignty", "gdpr", "region", "cross-border", "eu", "data location"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Fail-closed multi-region data sovereignty router pinning tenants to sovereign regions (e.g., eu-central-1, us-east-1, uk-london-1) and blocking unauthorized cross-border writes/exports with HTTP 403 and PDF 1.4 Residency Certificates.",
        "evidence_module": "signalforge/residency.py",
        "live_endpoint": "/residency",
    },
    {
        "control_id": "DR-04",
        "keywords": ["backup", "disaster recovery", "rpo", "rto", "restore", "retention", "legal hold", "erasure"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Online hot SQLite WAL backups into SHA-256 signed archives with fail-closed restore verification, plus legal-hold protected cold archival and GDPR/HIPAA tenant purge receipts.",
        "evidence_module": "signalforge/backup.py + signalforge/retention.py",
        "live_endpoint": "/compliance",
    },
    {
        "control_id": "CHG-05",
        "keywords": ["change management", "four-eyes", "dual control", "approval", "kill switch", "feature flag", "canary"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Four-eyes dual-control approval gates strictly forbidding self-approval (HTTP 403), deterministic SHA-256 canary feature flags, emergency kill-switches, and OPA-style Policy-as-Code CI gates.",
        "evidence_module": "signalforge/approvals.py + signalforge/flags.py + signalforge/policy_engine.py",
        "live_endpoint": "/approvals · /flags · /policy",
    },
    {
        "control_id": "AI-06",
        "keywords": ["ai", "agent", "mcp", "pii", "phi", "scrub", "redact", "guardrail", "budget"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "AI Agent Governance Gateway enforcing tool allowlists, rolling budget caps, and recursive PII/PHI scrubbing (SSNs, emails, phones, patient fields) on every MCP call, plus client-side zero-PHI EDF/CSV scrubbing.",
        "evidence_module": "signalforge/agent_guard.py + signalforge/ui/signal-desk.js",
        "live_endpoint": "/agent-guard · POST /mcp",
    },
    {
        "control_id": "INC-07",
        "keywords": ["incident", "capa", "postmortem", "mttr", "breach", "sentinel", "alert"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Tamper-evident SEV-1 to SEV-4 incident command, CAPA action tracking, MTTR telemetry, PDF 1.4 postmortems, and an Autonomous Sentinel watchdog that auto-contains critical findings.",
        "evidence_module": "signalforge/incidents.py + signalforge/sentinel.py",
        "live_endpoint": "/incidents · /sentinel",
    },
    {
        "control_id": "TPRM-08",
        "keywords": ["subprocessor", "vendor", "third-party", "baa", "dpa", "tprm", "federation"],
        "status": "SUPPORTED_VERIFIED",
        "answer": "Live Subprocessor & TPRM Risk Register auditing BAA/DPA/SOC 2/regional compliance with PDF 1.4 schedules, plus Zero-Trust Federated Evidence Exchange for sharing signed receipts with external hospitals or auditors.",
        "evidence_module": "signalforge/tprm.py + signalforge/federation.py",
        "live_endpoint": "/tprm · /federation",
    },
]

STANDARD_QUESTION_BANK: List[str] = [
    "How does your platform handle authentication, SSO, and RBAC?",
    "Do you maintain a tamper-evident 21 CFR Part 11 audit trail?",
    "Can you enforce EU GDPR data residency and block cross-border exports?",
    "How are backups, disaster recovery, and legal-hold retention verified?",
    "Do you enforce four-eyes dual-control change approvals and kill-switches?",
    "How do you scrub PII/PHI and govern AI agents calling MCP tools?",
    "How are security incidents, CAPA actions, and postmortems tracked?",
    "Can you provide a subprocessor register with BAA/DPA status?",
]


def answer_security_questionnaire(
    questions: List[str],
    prospect_org: str = "Enterprise Security Review",
) -> Dict[str, Any]:
    """Deterministically answer buyer security questions from verified controls; unknown items fail-safe to MANUAL_REVIEW_REQUIRED."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    answers: List[Dict[str, Any]] = []
    auto_answered = 0
    manual_review = 0

    for idx, q in enumerate(questions, 1):
        q_clean = str(q).strip()
        q_low = q_clean.lower()
        best_match: Optional[Dict[str, Any]] = None
        best_hits = 0
        for entry in VERIFIED_CONTROL_KB:
            hits = sum(1 for kw in entry["keywords"] if kw in q_low)
            if hits > best_hits:
                best_hits = hits
                best_match = entry

        if best_match is not None and best_hits > 0:
            auto_answered += 1
            answers.append({
                "index": idx,
                "question": q_clean,
                "status": best_match["status"],
                "control_id": best_match["control_id"],
                "answer": best_match["answer"],
                "evidence_module": best_match["evidence_module"],
                "live_endpoint": best_match["live_endpoint"],
            })
        else:
            manual_review += 1
            answers.append({
                "index": idx,
                "question": q_clean,
                "status": "MANUAL_REVIEW_REQUIRED",
                "control_id": "UNMAPPED",
                "answer": "No verified automated technical control matched this question; route to CISO / Legal for manual attestation.",
                "evidence_module": "none",
                "live_endpoint": "none",
            })

    result: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.rfp_security_response.v1",
        "generated_at_utc": ts,
        "prospect_org": prospect_org.strip() or "Enterprise Security Review",
        "questions_total": len(answers),
        "auto_answered_verified": auto_answered,
        "manual_review_required": manual_review,
        "answers": answers,
        "truth_in_evidence": "Only controls implemented and verified in SignalForge are auto-answered; unmapped items are explicitly flagged MANUAL_REVIEW_REQUIRED.",
    }
    result["response_sha256"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode("utf-8")).hexdigest()
    return result


def build_rfp_binder_zip(response: Dict[str, Any]) -> bytes:
    """Package a SHA-256 signed Enterprise RFP Evidence Binder ZIP (JSON, CSV, Markdown & MANIFEST_SHA256.json)."""
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["index", "status", "control_id", "question", "answer", "evidence_module", "live_endpoint"])
    for a in response.get("answers", []):
        writer.writerow([a["index"], a["status"], a["control_id"], a["question"], a["answer"], a["evidence_module"], a["live_endpoint"]])

    md_lines = [
        f"# Enterprise Security Questionnaire Response — {response['prospect_org']}",
        "",
        f"- **Generated**: {response['generated_at_utc']}",
        f"- **Verified Auto-Answered**: {response['auto_answered_verified']} / {response['questions_total']}",
        f"- **Flagged for Manual Review**: {response['manual_review_required']}",
        f"- **Response SHA-256**: `{response['response_sha256']}`",
        "",
    ]
    for a in response.get("answers", []):
        md_lines.append(f"### Q{a['index']}. {a['question']}")
        md_lines.append(f"- **Status**: `{a['status']}` (`{a['control_id']}`)")
        md_lines.append(f"- **Answer**: {a['answer']}")
        md_lines.append(f"- **Evidence**: `{a['evidence_module']}` · `{a['live_endpoint']}`\n")

    files: Dict[str, bytes] = {
        "RFP_ANSWERS.json": (json.dumps(response, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        "RFP_ANSWERS.csv": csv_buf.getvalue().encode("utf-8"),
        "EXECUTIVE_SUMMARY.md": ("\n".join(md_lines) + "\n").encode("utf-8"),
    }
    manifest = {
        "schema": "signalforge.rfp_binder_manifest.v1",
        "prospect_org": response["prospect_org"],
        "response_sha256": response["response_sha256"],
        "files_sha256": {fn: hashlib.sha256(raw).hexdigest() for fn, raw in files.items()},
    }
    manifest["binder_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn, raw in files.items():
            zf.writestr(fn, raw)
        zf.writestr("MANIFEST_SHA256.json", (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return buf.getvalue()
