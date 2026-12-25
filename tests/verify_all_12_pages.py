import os
import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
OUT_DIR = Path(os.environ.get("SF_ARTIFACT_DIR", Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"))
PAGES = ["showcase", "robosafe", "finaudit", "iot", "medreg", "biotrial", "toolchain", "sandbox", "security", "pricing", "whitepaper", "ops"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        pass


def main():
    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}/index.html"

    console_errors = []
    page_errors = []
    overflow_pages = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # Full 12-page sweep
        for pid in PAGES:
            page.goto(f"{base}#{pid}", wait_until="networkidle")
            page.wait_for_timeout(180)
            ov = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            if ov:
                overflow_pages.append(pid)

        # 1. Live CSV Sandbox — Failing RoboSafe CSV (Exit 2)
        page.goto(f"{base}#sandbox", wait_until="networkidle")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "page_sandbox_fail_1440.png"), full_page=False)

        # 2. Switch to FinAudit failing CSV -> then Load clean passing file (Exit 0)
        page.get_by_role("button", name="FinAudit · Books").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Load clean passing file").click()
        page.wait_for_timeout(200)
        page.locator("text=Pick a product preset").first.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "page_sandbox_pass_1440.png"), full_page=False)

        # 3. Live CSV Sandbox in Native Warm Dark Mode (`research-dark`)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Load failing file").click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "page_sandbox_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"PAGES_CHECKED={len(PAGES)} OVERFLOWS={overflow_pages} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
