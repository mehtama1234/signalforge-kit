import http.server
import json
import socketserver
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\signalforge-kit\docs\studio-app")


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
    url = f"http://127.0.0.1:{port}/index.html#security"

    intact_payload = {
        "product": "RoboSafe Gate",
        "chainIntact": True,
        "entries": [
            {"index": 1, "runId": "r1", "prevSeal": "GENESIS", "sealSha256": "aaaa1111bbbb2222cccc3333"},
            {"index": 2, "runId": "r2", "prevSeal": "aaaa1111bbbb", "sealSha256": "dddd4444eeee5555ffff6666"}
        ]
    }
    tampered_payload = {
        "product": "RoboSafe Gate",
        "chainIntact": True,
        "entries": [
            {"index": 1, "runId": "r1", "prevSeal": "GENESIS", "sealSha256": "ff991111bbbb2222cccc3333"},
            {"index": 2, "runId": "r2", "prevSeal": "aaaa1111bbbb", "sealSha256": "dddd4444eeee5555ffff6666"}
        ]
    }

    page_errors = []
    with tempfile.TemporaryDirectory() as td:
        p_ok = Path(td) / "robosafe_audit_chain.json"
        p_bad = Path(td) / "robosafe_tampered_chain.json"
        p_ok.write_text(json.dumps(intact_payload), encoding="utf-8")
        p_bad.write_text(json.dumps(tampered_payload), encoding="utf-8")

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 960})
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(300)

            inp = page.locator('input[aria-label="Upload exported JSON chain for offline verification"]')
            inp.set_input_files(str(p_ok))
            page.wait_for_timeout(200)
            assert page.locator("text=VERIFIED OFFLINE").is_visible()

            inp.set_input_files(str(p_bad))
            page.wait_for_timeout(200)
            assert page.locator("text=TAMPER DETECTED").is_visible()

            browser.close()

    httpd.shutdown()
    assert not page_errors, f"Page errors: {page_errors}"
    print("[PASS] Offline JSON Chain Verifier verified intact chain and caught tampered chain with 0 page errors.")


if __name__ == "__main__":
    main()
