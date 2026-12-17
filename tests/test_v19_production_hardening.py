"""SignalForge Kit v1.9.0 — Production Hardening, Dockerfile, .env.example & Resilient SDK Tests."""

from __future__ import annotations

import http.server
import json
import subprocess
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_dockerfile_env_example_and_gitignore_hygiene():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "USER 10001:10001" in dockerfile
    assert "SIGNALFORGE_HOST=0.0.0.0" in dockerfile
    assert "/healthz" in dockerfile
    assert "COPY signalforge/ ./signalforge/" in dockerfile
    assert (ROOT / ".env.example").exists()
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".tmp_doctor_data/" in gitignore
    assert ".pytest_cache/" in gitignore


def test_python_sdk_exponential_backoff_retry_recovery():
    from signalforge.sdk import SignalForgeClient

    hits = {"count": 0}

    class FlakyHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits["count"] += 1
            if hits["count"] <= 2:
                self.send_response(503)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"TRANSIENT_OVERLOAD"}')
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "recovered_on": hits["count"]}).encode("utf-8"))

        def log_message(self, format, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), FlakyHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        client = SignalForgeClient(f"http://127.0.0.1:{port}", retries=2, retry_delay=0.01)
        out = client.healthz()
        assert out["ok"] is True
        assert out["recovered_on"] == 3
    finally:
        srv.shutdown()
        srv.server_close()


def test_js_sdk_syntax_and_retry_recovery():
    hits = {"count": 0}

    class FlakyHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits["count"] += 1
            if hits["count"] <= 2:
                self.send_response(503)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"TRANSIENT"}')
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "recovered": hits["count"]}).encode("utf-8"))

        def log_message(self, format, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), FlakyHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        sdk_url = (ROOT / "signalforge" / "sdk.mjs").as_uri()
        code = (
            f"import {{ SignalForgeClient }} from '{sdk_url}';"
            f"const c = new SignalForgeClient('http://127.0.0.1:{port}', {{ retries: 2, retryDelayMs: 10 }});"
            "const r = await c.healthz();"
            "if (!r.ok || r.recovered !== 3) process.exit(1);"
        )
        res = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=15)
        assert res.returncode == 0, f"JS SDK retry check failed: {res.stderr}"
    finally:
        srv.shutdown()
        srv.server_close()
