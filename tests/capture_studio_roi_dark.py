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
    url = f"http://127.0.0.1:{port}/index.html"

    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(400)

        overflow_light = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Light mode ROI Calculator (switch to FinAudit preset to prove interactivity)
        roi_heading = page.locator("text=Estimate hours and money saved for your own team").first
        roi_heading.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="FinAudit · Company books").click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "showcase_roi_light_1440.png"), full_page=False)

        # 2. Switch to Warm Dark Mode and capture Architecture Blueprint + SankeyFlow
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(300)
        overflow_dark = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        bp_heading = page.locator("text=One shared engine underneath, five products on top").first
        bp_heading.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "showcase_dark_blueprint_1440.png"), full_page=False)

        # 3. Warm Dark Mode ROI Calculator (switch back to RoboSafe)
        roi_heading.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.get_by_role("button", name="RoboSafe · Robot updates").click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "showcase_dark_roi_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW_LIGHT={overflow_light} OVERFLOW_DARK={overflow_dark}")
    print(f"CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
