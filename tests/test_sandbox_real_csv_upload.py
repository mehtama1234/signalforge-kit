import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\signalforge-kit\docs\studio-app")
DATASETS = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\signalforge-kit\pilot-kit\datasets")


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
    url = f"http://127.0.0.1:{port}/index.html#sandbox"

    page_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(300)

        file_input = page.locator('input[aria-label="Upload real CSV file to sandbox"]')

        # 1. Upload FinAudit penny-gap CSV -> must auto-detect FinAudit and show Exit 2!
        file_input.set_input_files(str(DATASETS / "finaudit_q4_penny_gap.csv"))
        page.wait_for_timeout(250)
        assert page.locator("text=auto-matched FinAudit").is_visible()
        assert page.locator("text=Mismatch of $-0.01").is_visible()

        # 2. Upload BioTrial leaky PHI CSV -> must auto-detect BioTrial and catch raw email/SSN!
        file_input.set_input_files(str(DATASETS / "biotrial_site04_leaky_phi.csv"))
        page.wait_for_timeout(250)
        assert page.locator("text=auto-matched BioTrial").is_visible()
        assert page.locator("text=Raw email detected").first.is_visible()

        # 3. Upload RoboSafe clean CSV -> must auto-detect RoboSafe and flip to Exit 0!
        file_input.set_input_files(str(DATASETS / "robosafe_cell_b04_pass.csv"))
        page.wait_for_timeout(250)
        assert page.locator("text=auto-matched RoboSafe").is_visible()
        assert page.locator("text=PASS · EXIT 0").is_visible()

        browser.close()

    httpd.shutdown()
    assert not page_errors, f"Page errors: {page_errors}"
    print("[PASS] Real pilot-kit CSV uploads auto-detected FinAudit (Exit 2), BioTrial (PHI blocked), and RoboSafe (Exit 0) with 0 errors.")


if __name__ == "__main__":
    main()
