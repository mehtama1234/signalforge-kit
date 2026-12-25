"""Capture DPR-2 Deep FinAudit Desk Screenshots (CloseFlow + MatchTable + CauseBar, and AreaControls + SignOffLadder + EvidencePacket)."""
from __future__ import annotations
import os

import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, List

STUDIO_DIR = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
OUT_DIR = Path(os.environ.get("SF_ARTIFACT_DIR", Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"))


def main() -> int:
    from playwright.sync_api import sync_playwright

    class _QuietHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(STUDIO_DIR), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:
            return

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _QuietHandler)
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}/"
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                page = ctx.new_page()
                p_errs: List[str] = []
                page.on("pageerror", lambda e: p_errs.append(str(e)))
                page.goto(base, wait_until="networkidle", timeout=15000)
                page.get_by_role("button", name="FinAudit", exact=True).click()
                page.wait_for_timeout(200)
                page.get_by_role("button", name="Test AML Unmatched Wire").click()
                page.wait_for_timeout(250)
                page.evaluate("() => window.scrollTo(0, 390)")
                page.wait_for_timeout(150)
                page.screenshot(path=str(OUT_DIR / "finaudit_deep_close_match_1440.png"), full_page=False)

                page.evaluate("() => window.scrollTo(0, 1180)")
                page.wait_for_timeout(150)
                page.screenshot(path=str(OUT_DIR / "finaudit_deep_ladder_packet_1440.png"), full_page=False)
                ov = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                ctx.close()
                print(json.dumps({"ok": True, "page_errors": p_errs, "overflow": ov}, indent=2))
            finally:
                browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
