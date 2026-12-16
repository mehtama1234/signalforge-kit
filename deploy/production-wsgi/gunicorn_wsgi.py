"""Production Gunicorn / Waitress WSGI entrypoint for any SignalForge SaaS app.

Run locally or in Docker:
    gunicorn --bind 0.0.0.0:8000 --workers 4 --threads 4 --timeout 30 gunicorn_wsgi:application
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from signalforge.wsgi import build_wsgi_app


def _load_saas_app():
    app_file = Path(os.environ.get("SIGNALFORGE_APP_FILE", "examples/biotrial-vault/app.py")).resolve()
    spec = importlib.util.spec_from_file_location("sf_prod_app", str(app_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot_load_app_file: {app_file}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


_data_dir = Path(os.environ.get("SIGNALFORGE_DATA_DIR", "/var/lib/signalforge/data"))
_max_body = int(os.environ.get("SIGNALFORGE_MAX_BODY_BYTES", str(10 * 1024 * 1024)))
application, _shutdown = build_wsgi_app(_load_saas_app(), data_dir=_data_dir, max_body_bytes=_max_body)
