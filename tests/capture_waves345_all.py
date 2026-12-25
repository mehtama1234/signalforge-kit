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

    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # Wave 3: IoT QC -> Vaccine Cold Vault (4.0 °C)
        page.goto(f"{base}#iot", wait_until="networkidle")
        page.wait_for_timeout(300)
        ov1 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Vaccine Cold Vault (4.0 °C)").click()
        page.wait_for_timeout(200)
        page.locator("text=Six room temperature sensors").first.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "wave3_iot_coldvault_1440.png"), full_page=False)

        # Wave 4: MedReg -> Rev 4.3-rc1 High-Power Radio (42.1 °C breach)
        page.goto(f"{base}#medreg", wait_until="networkidle")
        page.wait_for_timeout(300)
        ov2 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Rev 4.3-rc1 · High-Power Radio").click()
        page.wait_for_timeout(250)
        page.locator("text=Inside the wearable patch").first.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "wave4_medreg_rev43_1440.png"), full_page=False)

        # Wave 5: BioTrial -> Oncology Phase II · Site 11 (Zurich) in Native Warm Dark Mode
        page.goto(f"{base}#biotrial", wait_until="networkidle")
        page.wait_for_timeout(300)
        ov3 = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Oncology Phase II · Site 11 (Zurich)").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Warm dark").click()
        page.wait_for_timeout(250)
        page.locator("text=Raw clinic file").first.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "wave5_biotrial_zurich_dark_1440.png"), full_page=False)

        browser.close()

    httpd.shutdown()
    print(f"OVERFLOWS={ov1},{ov2},{ov3} PAGE_ERRORS={len(page_errors)}")
    for e in page_errors:
        print("ERR:", e)


if __name__ == "__main__":
    main()
