"""SignalForge Kit — Zero-Dependency, Modular, Scalable Regulated SaaS Framework & Signal Desk UI Kit."""
from __future__ import annotations

from signalforge.agent_guard import AgentPolicyGuard, scrub_pii_value
from signalforge.approvals import ApprovalGateStore
from signalforge.attestation import generate_master_attestation, verify_signed_zip, verify_signed_zip_bytes
from signalforge.backup import create_verified_backup, restore_verified_backup
from signalforge.billing_ledger import export_invoice_pdf, generate_monthly_statement, mark_invoice_paid, record_billable_usage
from signalforge.control_plane import evaluate_control_plane_readiness, export_readiness_pdf
from signalforge.core import SecurityGuard, TenantStore, get_postgres_rls_sql, make_request_id, verify_stripe_webhook
from signalforge.evidence import build_branded_pdf, build_signed_dossier_zip, parse_csv_rows
from signalforge.federation import FederationLedger
from signalforge.flags import FeatureFlagStore
from signalforge.incidents import IncidentStore
from signalforge.keys import KeyRing
from signalforge.onboarding import build_onboarding_welcome_zip, provision_enterprise_tenant
from signalforge.orchestrator import MultiAppMCPOrchestrator
from signalforge.outbox import EventOutbox
from signalforge.packs import install_domain_pack, list_domain_packs
from signalforge.policy_engine import POLICY_PRESETS, evaluate_policy, list_policy_presets
from signalforge.registry import build_registry_pack_zip, install_registry_pack, list_registry_packs
from signalforge.residency import DataResidencyRouter
from signalforge.retention import get_legal_hold, run_retention_sweep, set_legal_hold
from signalforge.rfp_responder import STANDARD_QUESTION_BANK, answer_security_questionnaire, build_rfp_binder_zip
from signalforge.roi_proposal import export_proposal_pdf, generate_enterprise_proposal
from signalforge.runtime import SaaSApp
from signalforge.sandbox import run_ephemeral_sandbox_scenario
from signalforge.sdk import SignalForgeClient
from signalforge.sentinel import run_sentinel_cycle
from signalforge.sso import issue_sso_assertion, verify_sso_assertion
from signalforge.tprm import SubprocessorRegistry

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "SaaSApp",
    "SecurityGuard",
    "TenantStore",
    "SignalForgeClient",
    "MultiAppMCPOrchestrator",
    "KeyRing",
    "EventOutbox",
    "FeatureFlagStore",
    "IncidentStore",
    "ApprovalGateStore",
    "AgentPolicyGuard",
    "scrub_pii_value",
    "DataResidencyRouter",
    "verify_signed_zip",
    "verify_signed_zip_bytes",
    "generate_master_attestation",
    "run_sentinel_cycle",
    "list_registry_packs",
    "install_registry_pack",
    "build_registry_pack_zip",
    "FederationLedger",
    "generate_enterprise_proposal",
    "export_proposal_pdf",
    "run_ephemeral_sandbox_scenario",
    "POLICY_PRESETS",
    "evaluate_policy",
    "list_policy_presets",
    "SubprocessorRegistry",
    "STANDARD_QUESTION_BANK",
    "answer_security_questionnaire",
    "build_rfp_binder_zip",
    "evaluate_control_plane_readiness",
    "export_readiness_pdf",
    "install_domain_pack",
    "list_domain_packs",
    "build_branded_pdf",
    "build_signed_dossier_zip",
    "parse_csv_rows",
    "get_postgres_rls_sql",
    "make_request_id",
    "verify_stripe_webhook",
    "create_verified_backup",
    "restore_verified_backup",
    "record_billable_usage",
    "generate_monthly_statement",
    "mark_invoice_paid",
    "export_invoice_pdf",
    "provision_enterprise_tenant",
    "build_onboarding_welcome_zip",
    "set_legal_hold",
    "get_legal_hold",
    "run_retention_sweep",
    "issue_sso_assertion",
    "verify_sso_assertion",
]
