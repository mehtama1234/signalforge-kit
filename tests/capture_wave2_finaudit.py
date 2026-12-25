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
    url = f"http://127.0.0.1:{port}/index.html#finaudit"

    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(350)
        ov = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Switch to EU Subsidiary and inject $0.01 Gap
        page.get_by_role("button", name="EU Subsidiary · FY2026 Q4").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Inject $0.01 Gap").click()
        page.wait_for_timeout(250)
        page.locator("text=EU Subsidiary · Quarter-End Close").first.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "wave2_finaudit_entity_gap_1440.png"), full_page=False)

        # 2. Scroll to Quarter Cash Bridge Waterfall
        page.locator("text=Quarter Cash Bridge").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "wave2_finaudit_waterfall_1440.png"), full_page=False)

        # 3. Warm Dark Mode (`research-dark`) Cash Bridge Waterfall
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "wave2_finaudit_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW={ov} PAGE_ERRORS={len(page_errors)}")
    for e in page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
