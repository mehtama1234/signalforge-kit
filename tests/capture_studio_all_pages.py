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

        # 1. Toolchain & CLI Worktools page (simulate Exit 2 breach!)
        page.goto(f"{base}#toolchain", wait_until="networkidle")
        page.wait_for_timeout(350)
        ov_tool = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Simulate rule breach (Exit 2)").click()
        page.wait_for_timeout(200)
        page.locator("text=How the developer toolchain connects").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "page_toolchain_1440.png"), full_page=False)

        # 2. Security & Isolation Proof page (trigger live RLS block!)
        page.goto(f"{base}#security", wait_until="networkidle")
        page.wait_for_timeout(350)
        ov_sec = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Try reading Company B's logbook as Company A").click()
        page.wait_for_timeout(200)
        page.locator("text=Interactive Isolation Test").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "page_security_rls_1440.png"), full_page=False)

        # 3. Pilot & Pricing page (select 2 products + footer visible)
        page.goto(f"{base}#pricing", wait_until="networkidle")
        page.wait_for_timeout(350)
        ov_price = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.locator("text=Build your own 21-day pilot scope sheet").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.locator("text=FinAudit · Company books").click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "page_pricing_pilot_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOWS={ov_tool},{ov_sec},{ov_price} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
