"""69th Suite: Server-Side Auto-Policy Enforcement on Upload, Automatic HMAC-SHA256 `run.blocked` Webhook Delivery, Alerts Drawer & 4-Step Proof Checklist."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge import SignalForgeClient  # noqa: E402
from signalforge.domain_engines import get_domain_sample_csvs  # noqa: E402
from signalforge.gtm import build_workbench_html  # noqa: E402


def main() -> int:
    # 1. Scaffold a real RoboSafe Gate starter app and boot both the app + a live local webhook receiver
    received_hooks: List[Dict[str, Any]] = []

    class _HookHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            clen = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(clen).decode("utf-8") if clen else "{}"
            received_hooks.append({
                "path": self.path,
                "sig": self.headers.get("X-SignalForge-Signature", ""),
                "body": json.loads(body),
            })
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"received":true}')

        def log_message(self, format: str, *args: Any) -> None:
            return

    hook_srv = HTTPServer(("127.0.0.1", 0), _HookHandler)
    hook_port = hook_srv.server_address[1]
    threading.Thread(target=hook_srv.serve_forever, daemon=True).start()

    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            subprocess.run(
                [sys.executable, "-m", "signalforge", "init", "robosafe-auto", "--name", "RoboSafe Auto", "--template", "telemetry", "--out", tmp],
                cwd=str(REPO_ROOT),
                check=True,
                capture_output=True,
            )
            app_py = Path(tmp) / "robosafe-auto" / "app.py"
            spec = importlib.util.spec_from_file_location("sf_robo_auto_69", str(app_py))
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)

            srv = mod.app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp) / "data")
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                cli = SignalForgeClient(f"http://127.0.0.1:{port}")
                cli.register("ops@robosafe-auto.example.com", "AutoAlert!2026")

                # Register local webhook receiver
                wh = cli.call("POST", "/api/webhooks", {"url": f"http://127.0.0.1:{hook_port}/alerts", "events": ["run.blocked"]})
                assert wh["ok"] is True

                # Save a stricter per-tenant policy (110 N wall instead of default 150 N)
                pol = cli.call("POST", "/api/policy/thresholds", {"thresholds": {"max_torque_n": 110.0}})
                assert pol["ok"] is True and pol["policy_sha256"]

                # Upload the default passing CSV (peak 124 N) WITHOUT passing thresholds in the upload body
                pass_csv, _ = get_domain_sample_csvs("robosafe-auto", "telemetry")
                res = cli.call("POST", "/api/audit/upload", {"csv_text": pass_csv})
                assert res["ok"] is True
                assert res["passed"] is False, f"Expected saved 110 N tenant policy to block 124 N CSV: {res}"
                assert res["policy_sha256"] == pol["policy_sha256"]
                assert len(res["alerts_triggered"]) == 1
                assert res["alerts_triggered"][0]["delivered"] is True
                assert res["alerts_triggered"][0]["signature_header"].startswith("sha256=")

                # Confirm the local webhook receiver actually got the signed HMAC POST
                assert len(received_hooks) == 1
                assert received_hooks[0]["sig"].startswith("sha256=")
                assert received_hooks[0]["body"]["event_type"] == "run.blocked"

                # Confirm delivery audit log recorded HTTP 200
                dlvs = cli.call("GET", "/api/webhooks/deliveries")
                assert dlvs["ok"] is True and len(dlvs["deliveries"]) >= 1 and dlvs["deliveries"][0]["delivered"] is True
            finally:
                srv.shutdown()
                srv.server_close()
    finally:
        hook_srv.shutdown()
        hook_srv.server_close()

    # 2. Verify all 5 workbenches & GitHub Pages previews contain Proof Checklist & Alerts Drawer
    verticals = [
        ("robosafe-gate", "RoboSafe Gate", "telemetry"),
        ("finaudit-desk", "FinAudit Desk", "finance"),
        ("iot-telemetry-qc", "IoT Telemetry QC", "telemetry"),
        ("medreg-check", "MedReg Check", "compliance"),
        ("biotrial-vault", "BioTrial Vault", "compliance"),
    ]
    previews_root = REPO_ROOT / "docs" / "previews"
    for slug, name, tpl in verticals:
        html = build_workbench_html(slug, name, tpl)
        for tok in ("proofChecklist", "webhookDrawer", "registerAlertWebhook", "sendTestAlertWebhook", "markProofStep"):
            assert tok in html, f"{slug} workbench missing {tok}"
        if previews_root.is_dir():
            p_html = (previews_root / slug / "index.html").read_text(encoding="utf-8")
            for tok in ("proofChecklist", "webhookDrawer", "registerAlertWebhook", "sendTestAlertWebhook", "markProofStep"):
                assert tok in p_html, f"GitHub Pages preview {slug}/index.html missing {tok}"

    print("[PASS] 69th Suite: Server-Side Auto-Policy Enforcement, Live HMAC-SHA256 `run.blocked` Webhook Delivery, Alerts Drawer & 4-Step Proof Checklist verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
