import os
import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
OUT_DIR = Path(os.environ.get("SF_ARTIFACT_DIR", Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"))
PAGES = ["showcase", "robosafe", "finaudit", "iot", "medreg", "biotrial", "toolchain", "security", "pricing", "whitepaper", "ops"]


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
    overflow_pages = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # Full 11-page sweep
        for pid in PAGES:
            page.goto(f"{base}#{pid}", wait_until="networkidle")
            page.wait_for_timeout(200)
            ov = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            if ov:
                overflow_pages.append(pid)

        # 1. Context-aware RoboSafe 5-Slide Deck (auto-opens RoboSafe deck when on #robosafe!)
        page.goto(f"{base}#robosafe", wait_until="networkidle")
        page.wait_for_timeout(250)
        page.get_by_role("button", name="Deck", exact=True).click()
        page.wait_for_timeout(250)
        robo_deck_ok = page.locator("text=ROBOSAFE · SLIDE 1 OF 5").is_visible()
        page.screenshot(path=str(OUT_DIR / "studio_deck_robosafe_1440.png"), full_page=False)

        # 2. Switch to BioTrial 5-Slide Deck in Warm Dark Mode
        page.get_by_role("button", name="BioTrial (5)").click()
        page.wait_for_timeout(200)
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Deck", exact=True).click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="BioTrial (5)").click()
        page.wait_for_timeout(200)
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(200)
        bio_deck_ok = page.locator("text=BIOTRIAL · SLIDE 2 OF 5").is_visible()
        page.screenshot(path=str(OUT_DIR / "studio_deck_biotrial_dark_1440.png"), full_page=False)

        # 3. Close deck, switch back to Paper Light, verify editorial footer on Showcase
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        page.get_by_role("button", name="Paper light").click()
        page.wait_for_timeout(150)
        page.goto(f"{base}#showcase", wait_until="networkidle")
        page.wait_for_timeout(250)
        page.locator("footer").scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT_DIR / "studio_footer_all11_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"PAGES_CHECKED={len(PAGES)} OVERFLOWS={overflow_pages} ROBO_DECK={robo_deck_ok} BIO_DECK={bio_deck_ok}")
    print(f"CONSOLE_ERRORS={len(console_errors)} PAGE_ERRORS={len(page_errors)}")
    for e in console_errors + page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
