"""BioTrial Vault (21 CFR Part 11 Pharma) — Production SaaS App Scaffolded with SignalForge Kit (`compliance` template)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Tuple

from signalforge import SaaSApp, TenantStore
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
    result = evaluate_domain_csv("biotrial-vault", "compliance", csv_text)
    if result.get("error") == "empty_csv":
        return 400, {"ok": False, "error": "empty_csv"}
    passed = bool(result["passed"])
    rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), "biotrial-vault_csv_audit", {"rows": result["row_count"]}, result, passed)
    return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "analysis": result}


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
