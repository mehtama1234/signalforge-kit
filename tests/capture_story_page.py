import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\signalforge-kit\docs\studio-app")
OUT_DIR = Path(r"C:\Users\mehta\.gemini\antigravity\brain\73411254-2677-4f51-9c87-02722dc92738")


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

        # 1. Problem vs Solution Visual + Why It Is Hard
        page.locator("text=The Problem Space vs. Our Solution Space").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "page_story_problem_solution_1440.png"), full_page=False)

        # 2. Unique Value, Payback BarChart, How We Make Money & Distribution Channels
        page.locator("text=Why should any buyer care").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "page_story_payback_channels_1440.png"), full_page=False)

        # 3. Warm Dark Mode (`research-dark`) Distribution Flywheel
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(250)
        page.locator("text=Distribution Channels").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        ov2 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.screenshot(path=str(OUT_DIR / "page_story_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOWS={ov1},{ov2} PAGE_ERRORS={len(page_errors)}")
    for e in page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
