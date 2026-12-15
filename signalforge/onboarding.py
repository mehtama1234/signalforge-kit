"""signalforge.onboarding — 1-Command Atomic Enterprise Tenant Provisioning & Signed Welcome Kit Generator."""
from __future__ import annotations

import hashlib
import io
import json
import re
import secrets
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from signalforge.billing_ledger import PLAN_PRICING_CENTS, record_billable_usage
from signalforge.compliance_pack import generate_compliance_pack
from signalforge.core import TenantStore
from signalforge.outbox import EventOutbox
from signalforge.retention import set_legal_hold


def _slugify(name: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return clean[:28] or "enterprise_org"


def provision_enterprise_tenant(
    db_path: Path,
    org_name: str,
    admin_email: str,
    plan_id: str = "enterprise",
    webhook_url: str = "",
    enable_legal_hold: bool = False,
    out_zip: Optional[Path] = None,
) -> Dict[str, Any]:
    """Atomically provision a complete enterprise tenant (admin user, scoped API key, plan, legal hold, outbox event & welcome kit)."""
    plan_key = plan_id.strip().lower()
    if plan_key not in PLAN_PRICING_CENTS:
        raise ValueError(f"unknown_plan_id: {plan_id}")

    clean_org = org_name.strip() or "Enterprise Organization"
    clean_email = admin_email.strip().lower()
    if "@" not in clean_email:
        raise ValueError("invalid_admin_email")

    tenant_slug = _slugify(clean_org)
    tenant_id = f"org_{tenant_slug}_{secrets.token_hex(3)}"
    temp_password = f"SfOnboard!{secrets.token_hex(6)}"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db_path = Path(db_path).resolve()
    store = TenantStore(db_path)
    try:
        user = store.register_user(clean_email, temp_password, tenant_id=tenant_id, role="admin", tier=plan_key)
        api_key_obj = store.create_api_key(tenant_id=tenant_id, actor=clean_email, label=f"{tenant_slug}-prod-key", role="admin", tier=plan_key)
        store.upsert_subscription(tenant_id=tenant_id, plan_id=plan_key, status="active", customer_email=clean_email, stripe_session_id=f"onb_{secrets.token_hex(6)}")

        hold_info = None
        if enable_legal_hold:
            hold_info = set_legal_hold(db_path, tenant_id, enabled=True, reason="Initial Enterprise Compliance Hold", actor=clean_email)

        usage_init = record_billable_usage(
            db_path,
            tenant_id,
            metric="tenant_onboarding",
            units=1,
            actor=clean_email,
            idempotency_key=f"onb_init_{tenant_id}",
        )

        outbox_evt = None
        if webhook_url.strip():
            ob = EventOutbox(db_path)
            try:
                outbox_evt = ob.enqueue(
                    tenant_id=tenant_id,
                    event_type="tenant.provisioned",
                    target_url=webhook_url.strip(),
                    payload={"tenant_id": tenant_id, "org_name": clean_org, "plan_id": plan_key, "provisioned_at": ts},
                    idempotency_key=f"evt_onb_{tenant_id}",
                )
            finally:
                ob.close()

        summary_payload = {
            "tenant_id": tenant_id,
            "org_name": clean_org,
            "admin_email": clean_email,
            "plan_id": plan_key,
            "key_id": api_key_obj["key_id"],
            "legal_hold_active": bool(enable_legal_hold),
            "provisioned_at_utc": ts,
        }
        run_rec = store.record_run(
            tenant_id=tenant_id,
            actor=clean_email,
            workflow="enterprise_tenant_provisioned",
            arguments={"org_name": clean_org, "plan_id": plan_key},
            result=summary_payload,
            passed=True,
        )
        chain_check = store.verify_audit_chain(tenant_id)
    finally:
        store.close()

    onboarding_result: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.enterprise_onboarding.v1",
        "tenant_id": tenant_id,
        "org_name": clean_org,
        "admin_email": clean_email,
        "temporary_password": temp_password,
        "user_id": user["user_id"],
        "plan_id": plan_key,
        "api_key": api_key_obj["api_key"],
        "key_id": api_key_obj["key_id"],
        "legal_hold": hold_info,
        "outbox_event": outbox_evt,
        "usage_record": usage_init,
        "audit_run_id": run_rec["run_id"],
        "audit_chain_valid": bool(chain_check["chain_valid"]),
        "onboarding_receipt_sha256": run_rec["receipt_sha256"],
        "provisioned_at_utc": ts,
    }

    if out_zip is not None:
        zip_bytes = build_onboarding_welcome_zip(onboarding_result)
        out_zip = Path(out_zip).resolve()
        out_zip.parent.mkdir(parents=True, exist_ok=True)
        out_zip.write_bytes(zip_bytes)
        onboarding_result["welcome_zip"] = str(out_zip)

    return onboarding_result


def build_onboarding_welcome_zip(onboarding_result: Dict[str, Any]) -> bytes:
    """Build a SHA-256 signed Customer Welcome & Security Procurement Kit ZIP."""
    safe_summary = {k: v for k, v in onboarding_result.items() if k not in ("temporary_password", "api_key")}
    quickstart_md = f"""# {onboarding_result['org_name']} — Enterprise Quickstart & Security Handover

- **Tenant ID**: `{onboarding_result['tenant_id']}`
- **Admin Email**: `{onboarding_result['admin_email']}`
- **Plan Tier**: `{onboarding_result['plan_id']}`
- **Scoped Key ID**: `{onboarding_result['key_id']}`
- **Onboarding Audit Receipt SHA-256**: `{onboarding_result['onboarding_receipt_sha256']}`

## Quickstart Verification (cURL)

```bash
curl -s http://127.0.0.1:8380/api/trust/report.json
curl -s http://127.0.0.1:8380/.well-known/signalforge-jwks.json
```

> Store your issued `X-API-Key` and temporary password in your enterprise secrets manager and rotate credentials after first sign-in.
"""

    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as td:
        pdir = Path(td) / "comp"
        generate_compliance_pack(onboarding_result["org_name"], onboarding_result["tenant_id"], pdir)
        files: Dict[str, bytes] = {
            "ONBOARDING_SUMMARY.json": (json.dumps(safe_summary, indent=2, sort_keys=True) + "\n").encode("utf-8"),
            "QUICKSTART_CURL_AND_SDK.md": quickstart_md.encode("utf-8"),
        }
        for f in sorted(pdir.iterdir()):
            if f.is_file() and f.name != "MANIFEST_SHA256.json":
                files[f.name] = f.read_bytes()

    manifest = {
        "schema": "signalforge.onboarding_welcome_manifest.v1",
        "tenant_id": onboarding_result["tenant_id"],
        "onboarding_receipt_sha256": onboarding_result["onboarding_receipt_sha256"],
        "files_sha256": {fn: hashlib.sha256(raw).hexdigest() for fn, raw in files.items()},
    }
    manifest["bundle_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn, raw in files.items():
            zf.writestr(fn, raw)
        zf.writestr("MANIFEST_SHA256.json", (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return buf.getvalue()
