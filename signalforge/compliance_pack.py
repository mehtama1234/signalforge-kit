"""signalforge.compliance_pack — 1-Command SOC 2 Type II & FDA 21 CFR Part 11 Enterprise Procurement Pack Generator."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from signalforge.postgres_adapter import build_postgres_rls_policies_sql


def generate_compliance_pack(app_name: str, app_slug: str, out_dir: Path) -> Dict[str, Any]:
    """Emit a SHA-256 signed SOC 2 + 21 CFR Part 11 + PostgreSQL RLS enterprise security procurement pack."""
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    soc2_md = f"""# {app_name} (`{app_slug}`) — SOC 2 Trust Services Control Matrix

- **Generated**: {ts}
- **Framework**: SignalForge Kit v1.0.0

| Trust Principle | Control ID | Implemented Technical Control |
|---|---|---|
| Security (CC6.1) | Logical Access | Salted 120,000-iteration PBKDF2-HMAC-SHA256 user auth + HS256 JWT + SHA-256 hashed scoped API keys (`X-API-Key`) |
| Security (CC6.2) | Credential Lifecycle | Instant API key revocation (`DELETE /api/keys/{{id}}`), 15-min single-use SHA-256 password reset tokens, login `429` rate limiting |
| Security (CC6.6) | Boundary Protection | `10 MB` payload cap (`413`), non-root container UID `10001`, strict CORS & security headers (`nosniff`, `SAMEORIGIN`) |
| Confidentiality (C1.1) | Multi-Tenant Isolation | Tenant-partitioned queries locally (SQLite WAL) + PostgreSQL Row-Level Security (`app.tenant_id`) in multi-replica cloud |
| Privacy (P4.2) | Zero-PHI & Right to Erasure | Client-side browser EDF/CSV PHI scrubbing (`SignalDesk.scrubEdfHeader` / `scrubCsvPhi`) + `DELETE /api/tenant/purge` with cryptographic purge receipt |
| Processing Integrity (PI1.4) | Tamper-Evident Outputs | Canonical SHA-256 run receipts, on-demand verification (`GET /api/runs/{{id}}/verify`), and signed ZIP `MANIFEST_SHA256.json` |
"""

    cfr_md = f"""# {app_name} (`{app_slug}`) — FDA 21 CFR Part 11 Electronic Records Traceability

- **Generated**: {ts}
- **§11.10(a) Validation**: Automated deterministic verification suite (`signalforge verify`) validating auth, fail-closed gates, PDF 1.4, and ZIP manifests.
- **§11.10(b) Accurate Copies**: Branded PDF 1.4 (`report.pdf`) + machine-readable `audit_result.json` + `MANIFEST_SHA256.json`.
- **§11.10(e) Audit Trails**: Immutable chronological ledger (`sf_runs` / `nf_project_runs`) recording `tenant_id`, `actor`, `workflow`, `passed`, `created_at`, and `receipt_sha256`.
- **§11.10(g) Authority Checks**: Role-based claims (`founder`, `admin`, `qa_reviewer`, `clinician`) + explicit Human-in-the-Loop (HITL) cryptographic sign-off in `MultiAppMCPOrchestrator`.
- **§11.200 Electronic Signatures**: Cryptographic SHA-256 binding of reviewer email, role, timestamp, rationale, and upstream artifact digests.
"""

    retention_md = f"""# {app_name} (`{app_slug}`) — Data Retention, Zero-PHI & Purge Policy

1. **Client-Side Zero-PHI Mode**: Clinical EDF headers (bytes `8..168`) and CSV PHI columns (`patient_name`, `mrn`, `dob`, `ssn`, `email`, `phone`) can be scrubbed in-browser before transmission.
2. **Right to Erasure**: Authenticated tenants may execute `DELETE /api/tenant/purge` to delete all runs, projects, API keys, webhooks, delivery logs, usage events, and subscriptions, receiving a 64-char `purge_receipt_sha256`.
3. **Truth-in-Evidence Notice**: Automated technical controls support customer compliance programs; independent SOC 2 Type II attestation and customer QMS Part 11 validation remain required.
"""

    rls_sql = build_postgres_rls_policies_sql()

    files = {
        "SOC2_CONTROL_MATRIX.md": soc2_md.encode("utf-8"),
        "21_CFR_PART_11_TRACEABILITY.md": cfr_md.encode("utf-8"),
        "DATA_RETENTION_AND_PURGE_POLICY.md": retention_md.encode("utf-8"),
        "POSTGRES_RLS_SCHEMA.sql": rls_sql.encode("utf-8"),
    }
    for fname, raw in files.items():
        (out_dir / fname).write_bytes(raw)

    manifest: Dict[str, Any] = {
        "schema": "signalforge.enterprise_compliance_pack.v1",
        "app_slug": app_slug,
        "app_name": app_name,
        "generated_at": ts,
        "files_sha256": {fn: hashlib.sha256(raw).hexdigest() for fn, raw in files.items()},
    }
    manifest["pack_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
    (out_dir / "MANIFEST_SHA256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "out_dir": str(out_dir), "pack_sha256": manifest["pack_sha256"], "files": list(files.keys()) + ["MANIFEST_SHA256.json"]}
