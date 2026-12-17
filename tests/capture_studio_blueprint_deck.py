import http.server
import os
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
        page.wait_for_timeout(500)
        if console_errors or page_errors:
            print("EARLY_ERRORS:", console_errors, page_errors)
            browser.close()
            httpd.shutdown()
            return

        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")

        # 1. Scroll directly to the Architecture Blueprint section
        bp_heading = page.locator("text=One shared engine underneath, five products on top").first
        bp_heading.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT_DIR / "showcase_blueprint_1440.png"), full_page=False)

        # 2. Scroll to SankeyFlow section
        sf_heading = page.locator("text=What happens to 100 real files before release").first
        sf_heading.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT_DIR / "showcase_sankey_1440.png"), full_page=False)

        # 3. Test clicking the Architecture Blueprint RoboSafe tile
        page.get_by_role("button", name="Open RoboSafe workspace for Factory robots").click()
        page.wait_for_timeout(300)
        robo_visible = page.locator("text=Interactive Safety Instrument").is_visible()

        # Return to Showcase
        page.get_by_role("button", name="Showcase").click()
        page.wait_for_timeout(300)

        # 3. Open Executive Deck modal, advance once with ArrowRight, screenshot
        page.get_by_role("button", name="Deck (10 slides)").click()
        page.wait_for_timeout(300)
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(250)
        slide2_visible = page.locator("text=SLIDE 2 OF 10").is_visible()
        page.screenshot(path=str(OUT_DIR / "studio_executive_deck_1440.png"), full_page=False)

        # Close with Escape
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOW={overflow} ROBO_CLICK={robo_visible} SLIDE2={slide2_visible}")
    print(f"CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
