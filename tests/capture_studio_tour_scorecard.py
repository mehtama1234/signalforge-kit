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
        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Capture 5-Startup Side-by-Side Scorecard (Paper Light)
        sc = page.locator("text=All five products side by side").first
        sc.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT_DIR / "showcase_scorecard_1440.png"), full_page=False)

        # 2. Start Guided 4-Step Tour -> Advance to Step 2 (auto-navigates to RoboSafe)
        page.get_by_role("button", name="Tour (4 steps)").click()
        page.wait_for_timeout(350)
        page.get_by_role("button", name="Next step →").click()
        page.wait_for_timeout(500)
        step2_ok = page.locator("text=STEP 2 OF 4 · TEST A FAILURE").is_visible()
        page.screenshot(path=str(OUT_DIR / "studio_guided_tour_step2_1440.png"), full_page=False)

        # 3. Switch to Warm Dark Mode (`research-dark`) and advance to Step 3 (Locked Logbook)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Next step →").click()
        page.wait_for_timeout(500)
        step3_ok = page.locator("text=STEP 3 OF 4 · TAMPER-PROOF LOGBOOK").is_visible()
        page.screenshot(path=str(OUT_DIR / "studio_guided_tour_dark_step3_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW={overflow} STEP2={step2_ok} STEP3={step3_ok} CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
