"""67th Suite: Real Domain Workbench Schemas, Live Audit Ledger + Chain Verification, PDF/ZIP Dossiers & WebCrypto Static Previews."""
from __future__ import annotations

import http.client
import io
import json
import sys
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any, Dict, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge import SaaSApp, SignalForgeClient  # noqa: E402
from signalforge.domain_engines import evaluate_domain_csv, get_domain_sample_csvs  # noqa: E402
from signalforge.gtm import build_workbench_html  # noqa: E402


def _get_bytes(port: int, path: str, headers: Dict[str, str]) -> Tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", path, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def main() -> int:
    # 1. Verify all 5 vertical workbenches emit real domain schemas, ledger, findings & WebCrypto preview engine
    verticals = [
        ("robosafe-gate", "RoboSafe Gate", "telemetry", "torque_n,speed_mms,estop_ms"),
        ("finaudit-desk", "FinAudit Desk", "finance", "entry_id,bank_cents,erp_cents"),
        ("iot-telemetry-qc", "IoT Telemetry QC", "telemetry", "node_id,temp_c,fw_ver"),
        ("medreg-check", "MedReg Check", "compliance", "req_id,leakage_ua,thermal_c,emc_drops"),
        ("biotrial-vault", "BioTrial Vault", "compliance", "testRawPhiBlock"),
    ]
    for slug, name, tpl, marker in verticals:
        html = build_workbench_html(slug, name, tpl)
        for token in (
            marker,
            "domainFindingsHost",
            "runHistoryHost",
            "previewModeBanner",
            "evaluateDomainClientSide",
            "verifyRunHash",
            "verifyFullChain",
            "refreshServerLedger",
            "Run Sample Pass Now",
            "Run Sample Fail Now",
        ):
            assert token in html, f"{slug} workbench missing expected token: {token}"

    # 2. Boot live SaaSApp & verify full domain upload -> /api/runs/history -> /verify -> /verify-chain -> PDF + ZIP
    with tempfile.TemporaryDirectory() as td:
        app = SaaSApp(slug="finaudit-desk", name="FinAudit Desk")

        @app.route("POST", "/api/audit/upload", summary="Domain CSV Verification")
        def _upload(body: Dict[str, Any], claims: Dict[str, Any], store: Any) -> Tuple[int, Dict[str, Any]]:
            rep = evaluate_domain_csv("finaudit-desk", "finance", str(body.get("csv_text") or ""))
            rec = store.record_run(claims["tenant_id"], claims["sub"], "domain_audit", body, rep, bool(rep.get("passed")))
            return 200, {"ok": True, **rep, **rec}

        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(td))
        port = srv.server_address[1]
        base = f"http://127.0.0.1:{port}"
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            cli = SignalForgeClient(base)
            reg = cli.register("cpa@finaudit.example.com", "LedgerPass!2026")
            auth = {"Authorization": f"Bearer {reg['token']}"}

            pass_csv, fail_csv = get_domain_sample_csvs("finaudit-desk", "finance")
            d1 = cli.call("POST", "/api/audit/upload", {"csv_text": pass_csv})
            assert d1["passed"] is True and d1["total_variance_cents"] == 0

            d2 = cli.call("POST", "/api/audit/upload", {"csv_text": fail_csv})
            assert d2["passed"] is False and d2["total_variance_cents"] == 1

            # Verify Live Audit Ledger (/api/runs/history)
            hist = cli.call("GET", "/api/runs/history")
            assert hist["count"] >= 2 and len(hist["runs"]) >= 2

            # Verify single run receipt (/api/runs/<id>/verify)
            ver = cli.call("GET", f"/api/runs/{d1['run_id']}/verify")
            assert ver["integrity_valid"] is True

            # Verify full hash chain (/api/runs/verify-chain)
            ch = cli.call("GET", "/api/runs/verify-chain")
            assert ch["chain_valid"] is True and ch["entries_verified"] >= 2

            # Verify Branded PDF 1.4 & Signed ZIP Dossier
            st_p, pdf_bytes = _get_bytes(port, "/api/export.pdf", auth)
            assert st_p == 200 and pdf_bytes.startswith(b"%PDF-1.4")
            st_z, zip_bytes = _get_bytes(port, "/api/export.zip", auth)
            assert st_z == 200
            with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
                names = set(zf.namelist())
                assert any("manifest" in n.lower() for n in names), f"Missing manifest in ZIP: {names}"
        finally:
            srv.shutdown()
            srv.server_close()

    # 3. Verify exported GitHub Pages static previews carry the WebCrypto sandbox engine
    previews_root = REPO_ROOT / "docs" / "previews"
    if previews_root.is_dir():
        for slug, _, _, marker in verticals:
            p_html = (previews_root / slug / "index.html").read_text(encoding="utf-8")
            for token in (marker, "evaluateDomainClientSide", "previewModeBanner", "runHistoryHost", "verifyFullChain"):
                assert token in p_html, f"GitHub Pages preview {slug}/index.html missing {token}"

    print("[PASS] 67th Suite: Real Domain Workbench Schemas, Live Audit Ledger + Chain Verification, PDF/ZIP Dossiers & 5 WebCrypto Static Previews verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
