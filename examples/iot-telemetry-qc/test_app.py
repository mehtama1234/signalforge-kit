"""Domain-Specific Production Verification Test for IoT Telemetry QC (Edge Sensors) (`iot-telemetry-qc`)."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import threading
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
for cand in (APP_DIR, APP_DIR.parent, APP_DIR.parent.parent):
    if (cand / "signalforge").is_dir() and str(cand) not in sys.path:
        sys.path.insert(0, str(cand))

from signalforge import SignalForgeClient
from signalforge.domain_engines import get_domain_sample_csvs


def main() -> int:
    spec = importlib.util.spec_from_file_location("sf_startup_app", str(APP_DIR / "app.py"))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    pass_csv, fail_csv = get_domain_sample_csvs("iot-telemetry-qc", "telemetry")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = mod.app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            cli = SignalForgeClient(f"http://127.0.0.1:{port}")
            cli.register("qa@iot-telemetry-qc.example.com", "DomainPass!2026")
            r_ok = cli.call("POST", "/api/audit/upload", {"csv_text": pass_csv})
            assert r_ok["ok"] is True and r_ok["passed"] is True, f"Expected pass for iot-telemetry-qc: {r_ok}"
            r_fail = cli.call("POST", "/api/audit/upload", {"csv_text": fail_csv})
            assert r_fail["ok"] is True and r_fail["passed"] is False, f"Expected fail-closed stop for iot-telemetry-qc: {r_fail}"
            print(f"[PASS] iot-telemetry-qc domain test passed (pass={r_ok['analysis']['domain']}, fail-closed stop verified).")
        finally:
            srv.shutdown()
            srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
