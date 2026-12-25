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
    url = f"http://127.0.0.1:{port}/index.html#story"

    page_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(350)
        ov1 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Per-Startup Business Playbook (RoboSafe + All-5 GTM Table)
        card = page.locator("text=All 5 Startups — Problem, Value, Pricing & Distribution").first
        card.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "page_story_robosafe_playbook_1440.png"), full_page=False)

        # 2. Switch to BioTrial Vault Playbook in Warm Dark Mode (`research-dark`)
        page.get_by_role("main").get_by_role("button", name="BioTrial Vault", exact=True).click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(250)
        ov2 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.screenshot(path=str(OUT_DIR / "page_story_biotrial_playbook_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOWS={ov1},{ov2} PAGE_ERRORS={len(page_errors)}")
    for e in page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
