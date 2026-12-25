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

        # 1. Desktop 1440px: Visual Hash Chain Intact + Tampered
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(350)
        page.get_by_role("button", name="RoboSafe").first.click()
        page.wait_for_timeout(350)

        chain_btn = page.get_by_role("button", name="Try editing an old record")
        chain_btn.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "workbench_chain_intact_1440.png"), full_page=False)

        # Click tamper test!
        chain_btn.click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "workbench_chain_tampered_1440.png"), full_page=False)
        ctx.close()

        # 2. Mobile 390px: Showcase + ROI Calculator + zero overflow check
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        mpage = mctx.new_page()
        mpage.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        mpage.on("pageerror", lambda e: page_errors.append(str(e)))

        mpage.goto(url, wait_until="networkidle")
        mpage.wait_for_timeout(400)
        overflow_mobile = mpage.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        roi = mpage.locator("text=Estimate hours and money saved for your own team").first
        roi.scroll_into_view_if_needed()
        mpage.wait_for_timeout(300)
        mpage.screenshot(path=str(OUT_DIR / "showcase_mobile_390_roi.png"), full_page=False)
        mctx.close()

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW_MOBILE={overflow_mobile} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
