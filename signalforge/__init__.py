"""SignalForge Kit — Zero-Dependency, Modular, Scalable Regulated SaaS Framework & Signal Desk UI Kit."""
from __future__ import annotations

from signalforge.backup import create_verified_backup, restore_verified_backup
from signalforge.core import SecurityGuard, TenantStore, get_postgres_rls_sql, make_request_id, verify_stripe_webhook
from signalforge.evidence import build_branded_pdf, build_signed_dossier_zip, parse_csv_rows
from signalforge.orchestrator import MultiAppMCPOrchestrator
from signalforge.packs import install_domain_pack, list_domain_packs
from signalforge.runtime import SaaSApp
from signalforge.sdk import SignalForgeClient
from signalforge.sso import issue_sso_assertion, verify_sso_assertion

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "SaaSApp",
    "SecurityGuard",
    "TenantStore",
    "SignalForgeClient",
    "MultiAppMCPOrchestrator",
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
    "issue_sso_assertion",
    "verify_sso_assertion",
]
