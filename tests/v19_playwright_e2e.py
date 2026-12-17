"""SignalForge Kit v1.9.0 — Real Headless Chromium Playwright Browser E2E Verification."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8419
BASE = f"http://127.0.0.1:{PORT}"

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "signalforge",
            "dev",
            str(ROOT / "examples" / "finaudit-desk" / "app.py"),
            "--port",
            str(PORT),
        ],
        cwd=tmpdir,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        ready = False
        for _ in range(40):
            try:
                if opener.open(f"{BASE}/healthz", timeout=1).status == 200:
                    ready = True
                    break
            except Exception:
                time.sleep(0.25)
        assert ready, "SignalForge FinAudit starter failed to start on /healthz"

        console_errors: list[str] = []
        page_errors: list[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            for route, label in [("/", "Signal Desk Workbench"), ("/studio", "Visual App Studio"), ("/portal", "Enterprise Portal")]:
                resp = page.goto(f"{BASE}{route}", wait_until="networkidle")
                assert resp is not None and resp.status == 200, f"{route} returned {resp.status if resp else None}"
                assert len(page.locator("body").inner_text().strip()) > 60
                print(f"✓ Browser E2E [{route}]: {label} rendered HTTP 200")

            browser.close()

        assert len(page_errors) == 0, f"Uncaught page errors: {page_errors}"
        assert len(console_errors) == 0, f"Unexpected console errors: {console_errors}"
        print("\nALL 3 SIGNALFORGE-KIT REAL CHROMIUM PLAYWRIGHT E2E CHECKS PASSED (0 ERRORS)!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
