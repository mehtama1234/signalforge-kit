import os
import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
OUT_DIR = Path(os.environ.get("SF_ARTIFACT_DIR", Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"))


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

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # 1. Whitepaper top (OpeningBand + StatStrip + Empirical BarCharts)
        page.goto(f"{base}#whitepaper", wait_until="networkidle")
        page.wait_for_timeout(400)
        ov_light = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.screenshot(path=str(OUT_DIR / "page_whitepaper_top_1440.png"), full_page=False)

        # 2. Whitepaper 5-Track Audit Cutaway + Principles + Footer
        page.locator("text=Five-Track Production Readiness Audit").first.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "page_whitepaper_audit_1440.png"), full_page=False)

        # 3. Whitepaper in Native Warm Dark Mode (`research-dark`)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(300)
        ov_dark = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.screenshot(path=str(OUT_DIR / "page_whitepaper_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOWS={ov_light},{ov_dark} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
