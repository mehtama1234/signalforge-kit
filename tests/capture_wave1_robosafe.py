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
    url = f"http://127.0.0.1:{port}/index.html#robosafe"

    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(350)
        ov = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Switch to Cell A-12 and trigger Collision Spike (184 N) so live waveform breaches 150 N wall!
        page.get_by_role("button", name="Cell A-12 · Packaging (12 kg)").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Test Collision Spike (184 N)").click()
        page.wait_for_timeout(250)
        page.locator("text=Cell A-12 · Packaging").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "wave1_robosafe_waveform_breach_1440.png"), full_page=False)

        # 2. Scroll to Live Pre-Flash Safety Checklist (shows open dashed circles on breach!)
        page.locator("text=Live Pre-Flash Safety Checklist").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "wave1_robosafe_checklist_1440.png"), full_page=False)

        # 3. Switch to Warm Dark Mode (`research-dark`) and scroll back to Cell + Waveform
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(250)
        page.locator("text=Robot arm & worker zone").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "wave1_robosafe_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW={ov} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
