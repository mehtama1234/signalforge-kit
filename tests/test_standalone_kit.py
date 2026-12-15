"""Standalone SignalForge Kit Verification Suite (zero external dependencies)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    for slug in ("finaudit-desk", "medreg-check", "iot-telemetry-qc", "biotrial-vault", "robosafe-gate"):
        app_py = ROOT / "examples" / slug / "app.py"
        assert app_py.is_file()
        p = subprocess.run([sys.executable, "-m", "signalforge", "verify", str(app_py)], cwd=str(ROOT), capture_output=True, text=True, check=True)
        res = json.loads(p.stdout)
        assert res["ok"] is True and res["verdict"] == "SIGNALFORGE_APP_VERIFIED"

        d = subprocess.run([sys.executable, "-m", "signalforge", "deploy", "--check", str(app_py.parent)], cwd=str(ROOT), capture_output=True, text=True, check=True)
        dres = json.loads(d.stdout)
        assert dres["ok"] is True
    doc = subprocess.run([sys.executable, "-m", "signalforge", "doctor", str(ROOT / ".tmp_doctor_data"), "--min-score", "95"], cwd=str(ROOT), capture_output=True, text=True, check=True)
    assert json.loads(doc.stdout)["grade"] == "A+"
    print("[PASS] Standalone signalforge-kit verified across all 5 vertical showcase apps + 8-pillar `signalforge doctor`.")


if __name__ == "__main__":
    main()
