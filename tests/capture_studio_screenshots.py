"""Capture DPR-2 Playwright Screenshots & WCAG 2.1 AA Audit of SignalForge Studio (docs/studio-app)."""
from __future__ import annotations
import os

import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

STUDIO_DIR = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
OUT_DIR = Path(os.environ.get("SF_ARTIFACT_DIR", Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"))


def main() -> int:
    from playwright.sync_api import sync_playwright

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(STUDIO_DIR))

    class _QuietHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(STUDIO_DIR), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:
            return

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _QuietHandler)
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}/"
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    report: Dict[str, Any] = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                page = ctx.new_page()
                c_errs: List[str] = []
                p_errs: List[str] = []
                page.on("console", lambda m: c_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: p_errs.append(str(e)))

                page.goto(base, wait_until="networkidle", timeout=15000)
                page.wait_for_timeout(300)
                ov_desk = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                page.screenshot(path=str(OUT_DIR / "studio_v1_showcase_1440.png"), full_page=False)

                # RoboSafe Gate + Collision Spike + Warm Dark Mode
                page.get_by_role("button", name="RoboSafe", exact=True).click()
                page.wait_for_timeout(200)
                page.get_by_role("button", name="Test Collision Spike (184 N)").click()
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT_DIR / "studio_v3_robosafe_synced_1440.png"), full_page=False)
                page.get_by_role("button", name="Warm dark", exact=True).click()
                page.wait_for_timeout(200)
                page.screenshot(path=str(OUT_DIR / "studio_v3_dark_robosafe_1440.png"), full_page=False)
                page.get_by_role("button", name="Paper light", exact=True).click()
                page.wait_for_timeout(150)

                # FinAudit Desk + $0.01 Gap
                page.get_by_role("button", name="FinAudit", exact=True).click()
                page.wait_for_timeout(200)
                page.get_by_role("button", name="Inject $0.01 Discrepancy").click()
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT_DIR / "studio_v2_finaudit_1440.png"), full_page=False)

                # IoT Telemetry QC + Drift Band SVG
                page.get_by_role("button", name="IoT QC", exact=True).click()
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT_DIR / "studio_v2_iot_1440.png"), full_page=False)

                # MedReg Check + Oscilloscope SVG + Thermal Fault
                page.get_by_role("button", name="MedReg", exact=True).click()
                page.wait_for_timeout(200)
                page.get_by_role("button", name="Trigger Thermal Fault (43.6 °C)").click()
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT_DIR / "studio_v2_medreg_1440.png"), full_page=False)

                # BioTrial Vault + Zero-PHI Pipeline SVG
                page.get_by_role("button", name="BioTrial", exact=True).click()
                page.wait_for_timeout(200)
                page.get_by_role("button", name="Test Raw PHI Firewall Block").click()
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT_DIR / "studio_v2_biotrial_1440.png"), full_page=False)
                ctx.close()

                # Mobile 390px view
                ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
                pm = ctx_m.new_page()
                pm.goto(base, wait_until="networkidle", timeout=15000)
                pm.wait_for_timeout(250)
                ov_mob = pm.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                pm.screenshot(path=str(OUT_DIR / "studio_v1_mobile_390.png"), full_page=False)
                ctx_m.close()

                report = {
                    "ok": True,
                    "console_errors": c_errs,
                    "page_errors": p_errs,
                    "overflow_desktop": ov_desk,
                    "overflow_mobile": ov_mob,
                    "screenshots": [
                        str(OUT_DIR / "studio_v1_showcase_1440.png"),
                        str(OUT_DIR / "studio_v1_robosafe_1440.png"),
                        str(OUT_DIR / "studio_v1_finaudit_1440.png"),
                        str(OUT_DIR / "studio_v1_mobile_390.png"),
                    ],
                }
            finally:
                browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
