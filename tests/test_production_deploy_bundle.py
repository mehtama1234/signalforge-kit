"""64th Suite — Production Gunicorn/Postgres/Caddy Deploy Stack & PyPI/npm Release Workflow Verification.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _wsgi_get(wsgi_app: Any, path: str) -> Tuple[str, bytes]:
    env = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "CONTENT_LENGTH": "0", "wsgi.input": io.BytesIO(b"")}
    cap: Dict[str, Any] = {}

    def start_response(status: str, _hdrs: List[Tuple[str, str]]) -> None:
        cap["status"] = status

    body = b"".join(wsgi_app(env, start_response))
    return cap["status"], body


def main() -> int:
    dep_dir = ROOT / "deploy" / "production-wsgi"
    for fname in ("gunicorn_wsgi.py", "Dockerfile.prod", "docker-compose.prod.yml", "Caddyfile", ".env.production.example"):
        assert (dep_dir / fname).is_file(), f"Missing production deploy artifact: {fname}"

    df = (dep_dir / "Dockerfile.prod").read_text(encoding="utf-8")
    assert "USER sfuser" in df and "HEALTHCHECK" in df and "gunicorn" in df

    dc = (dep_dir / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "postgres:16-alpine" in dc and "caddy:2-alpine" in dc

    caddy = (dep_dir / "Caddyfile").read_text(encoding="utf-8")
    assert "Strict-Transport-Security" in caddy and "reverse_proxy app:8000" in caddy

    env_ex = (dep_dir / ".env.production.example").read_text(encoding="utf-8")
    assert "SIGNALFORGE_MASTER_KEY=" in env_ex and "STRIPE_SECRET_KEY=" in env_ex and "sk_live_" not in env_ex

    # Live import & WSGI smoke test of deploy/production-wsgi/gunicorn_wsgi.py
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        app_file = ROOT / "examples" / "biotrial-vault" / "app.py"
        if not app_file.is_file():
            # Scaffold a fresh app if running from bci-startup-factory
            env_sub = dict(os.environ)
            env_sub["PYTHONPATH"] = str(ROOT)
            subprocess.run(
                [sys.executable, "-m", "signalforge", "init", "prod-smoke", "--name", "Prod Smoke", "--template", "compliance", "--out", str(tmp_path / "apps")],
                check=True, capture_output=True, text=True, env=env_sub, timeout=30,
            )
            app_file = tmp_path / "apps" / "prod-smoke" / "app.py"

        os.environ["SIGNALFORGE_APP_FILE"] = str(app_file)
        os.environ["SIGNALFORGE_DATA_DIR"] = str(tmp_path / "data")
        spec = importlib.util.spec_from_file_location("sf_gunicorn_wsgi_test", str(dep_dir / "gunicorn_wsgi.py"))
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:
            st_h, raw_h = _wsgi_get(mod.application, "/healthz")
            assert st_h.startswith("200") and json.loads(raw_h.decode("utf-8"))["status"] == "ok"
            st_m, raw_m = _wsgi_get(mod.application, "/metrics")
            assert st_m.startswith("200") and b"sf_http_request_duration_ms_bucket" in raw_m
        finally:
            mod._shutdown()

    # Check release.yml when in standalone signalforge-kit
    rel_yml = ROOT / ".github" / "workflows" / "release.yml"
    if rel_yml.is_file():
        rtxt = rel_yml.read_text(encoding="utf-8")
        assert "pypa/gh-action-pypi-publish" in rtxt and "SBOM_CYCLONEDX_1_5.json" in rtxt and "npm publish" in rtxt

    cert = hashlib.sha256(f"{df}|{dc}|{caddy}".encode("utf-8")).hexdigest()
    print(f"[PASS] 64th Suite: Production Gunicorn/Postgres16/Caddy Deploy Stack & Live WSGI Entrypoint verified! Cert: {cert[:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
