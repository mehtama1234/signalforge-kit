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
        page.wait_for_timeout(450)
        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Waterfall chart (Where a 72-hour manual check goes)
        wf = page.locator("text=Where a 72-hour manual robot check goes").first
        wf.scroll_into_view_if_needed()
        page.wait_for_timeout(350)
        page.screenshot(path=str(OUT_DIR / "showcase_waterfall_1440.png"), full_page=False)

        # 2. TwoByTwo interactive pilot planner
        tbt = page.locator("text=Which product to pilot first").first
        tbt.scroll_into_view_if_needed()
        page.wait_for_timeout(350)
        page.screenshot(path=str(OUT_DIR / "showcase_twobytwo_1440.png"), full_page=False)

        # 3. Live Certificate Preview inside RoboSafe (stamp signer 1 so it shows live update!)
        page.get_by_role("button", name="RoboSafe").first.click()
        page.wait_for_timeout(350)
        stamp1 = page.locator(".sfs-stamp").first
        stamp1.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        stamp1.click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "workbench_cert_preview_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW={overflow} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
