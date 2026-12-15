"""BioTrial Vault (21 CFR Part 11 Pharma) — Scaffolded with SignalForge Kit (`compliance` template)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Tuple

from signalforge import SaaSApp, TenantStore, parse_csv_rows

APP_DIR = Path(__file__).resolve().parent

app = SaaSApp(
    slug="biotrial-vault",
    name="BioTrial Vault (21 CFR Part 11 Pharma)",
    version="1.0.0",
    charter_note="BioTrial Vault (21 CFR Part 11 Pharma) runs deterministic in-silico compliance verification; formal domain review remains required.",
    ui_html_path=APP_DIR / "index.html",
)


@app.route("POST", "/api/audit/upload", summary="Upload CSV & Run Fail-Closed Verification")
def upload_csv(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
    csv_text = str(body.get("csv_text") or "")
    if not csv_text.strip():
        return 400, {"ok": False, "error": "provide_csv_text"}
    rows = parse_csv_rows(csv_text)
    if not rows:
        return 400, {"ok": False, "error": "empty_csv"}
    failed_rows = [r for r in rows if (r.get("status") or "pass").lower() in {"fail", "error", "rejected", "denied"}]
    pass_rate = round(100.0 * (len(rows) - len(failed_rows)) / len(rows), 2)
    passed = pass_rate >= 85.0
    result = {
        "template": "compliance",
        "row_count": len(rows),
        "failed_rows": len(failed_rows),
        "pass_rate_pct": pass_rate,
        "passed": passed,
        "findings": [
            f"Parsed {len(rows)} rows ({pass_rate}% pass rate vs 85% floor)."
        ] + ([f"{len(failed_rows)} row(s) breached fail-closed threshold."] if not passed else []),
    }
    rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), "biotrial-vault_csv_audit", {"rows": len(rows)}, result, passed)
    return 200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "analysis": result}


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8400"))
    srv = app.build_server(host="0.0.0.0", port=p)
    print(f"BioTrial Vault (21 CFR Part 11 Pharma) live on http://127.0.0.1:{p}/ (Dev Console: /portal, Docs: /docs)")
    srv.serve_forever()
