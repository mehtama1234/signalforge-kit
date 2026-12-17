"""BioTrial Vault (21 CFR Part 11 Pharma) — Production SaaS App Scaffolded with SignalForge Kit (`compliance` template)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Tuple

from signalforge import SaaSApp, TenantStore
from signalforge.delivery import deliver_signed_webhook
from signalforge.domain_engines import evaluate_domain_csv
from signalforge.wsgi import build_wsgi_app

APP_DIR = Path(__file__).resolve().parent

app = SaaSApp(
    slug="biotrial-vault",
    name="BioTrial Vault (21 CFR Part 11 Pharma)",
    version="1.0.0",
    charter_note="BioTrial Vault (21 CFR Part 11 Pharma) runs deterministic in-silico compliance verification; formal domain review remains required.",
    ui_html_path=APP_DIR / "index.html",
)


@app.route("POST", "/api/audit/upload", summary="Upload CSV & Run Domain-Specific Fail-Closed Verification")
def upload_csv(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
    csv_text = str(body.get("csv_text") or "")
    if not csv_text.strip():
        return 400, {"ok": False, "error": "provide_csv_text"}
    tid = str(claims["tenant_id"])
    saved_pol = store.get_tenant_policy(tid)
    eff_thr = body.get("thresholds") if isinstance(body.get("thresholds"), dict) else (saved_pol["thresholds"] if saved_pol else None)
    result = evaluate_domain_csv("biotrial-vault", "compliance", csv_text, thresholds=eff_thr)
    if result.get("error") == "empty_csv":
        return 400, {"ok": False, "error": "empty_csv"}
    passed = bool(result["passed"])
    rec = store.record_run(tid, str(claims["sub"]), "biotrial-vault_csv_audit", {"rows": result["row_count"], "policy_sha256": result.get("policy_sha256", "")}, result, passed)
    alerts_triggered = []
    if not passed:
        for wh in store.list_webhooks(tid):
            if not wh.get("active", True):
                continue
            wid = str(wh["webhook_id"])
            ev_payload = {"app": "biotrial-vault", "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "findings": result.get("findings", [])[:5]}
            signed = store.sign_webhook_test(tid, wid, "run.blocked", ev_payload)
            if signed:
                alert_entry = {"webhook_id": wid, "event_type": "run.blocked", "signature_header": signed["signature_header"], "delivered": False}
                if str(wh.get("url", "")).startswith("http://127.0.0.1") or os.environ.get("SF_AUTO_DELIVER_WEBHOOKS") == "1":
                    full_wh = store.get_webhook_with_secret(tid, wid)
                    if full_wh:
                        dlv = deliver_signed_webhook(full_wh["url"], full_wh["secret"], tid, "run.blocked", ev_payload, max_attempts=1, timeout=2.0)
                        store.record_webhook_delivery(tid, wid, "run.blocked", dlv["delivered"], dlv["status_code"], dlv["attempts"], dlv["error"])
                        alert_entry["delivered"] = bool(dlv["delivered"])
                        alert_entry["status_code"] = int(dlv["status_code"])
                alerts_triggered.append(alert_entry)
    return 200, {
        "ok": True,
        "run_id": rec["run_id"],
        "receipt_sha256": rec["receipt_sha256"],
        "passed": passed,
        "failed_rows": result.get("failed_rows", 0),
        "findings": result.get("findings", []),
        "policy_sha256": result.get("policy_sha256", ""),
        "alerts_triggered": alerts_triggered,
        "analysis": result,
    }


def create_wsgi_app():
    """Return PEP 3333 WSGI callable for Gunicorn (`gunicorn "app:create_wsgi_app()"`)."""
    data_dir = Path(os.environ.get("SIGNALFORGE_DATA_DIR", str(APP_DIR / ".data")))
    wsgi_fn, _shutdown = build_wsgi_app(app, data_dir=data_dir)
    return wsgi_fn


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8400"))
    srv = app.build_server(host="0.0.0.0", port=p)
    print(f"BioTrial Vault (21 CFR Part 11 Pharma) live on http://127.0.0.1:{p}/ (Dev Console: /portal, Docs: /docs)")
    srv.serve_forever()
