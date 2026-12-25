"""65th Suite — Per-Startup Real Domain Engines (Robotics, Finance, IoT, Medical, Pharma) & Self-Contained Startup Tests.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge.domain_engines import evaluate_domain_csv, get_domain_sample_csvs


def main() -> int:
    # 1. Verify all 5 domain engines (both PASS and FAIL-CLOSED STOP!)
    checks = [
        ("robosafe-gate", "telemetry", "robotics"),
        ("finaudit-desk", "finance", "finance"),
        ("iot-telemetry-qc", "telemetry", "iot"),
        ("medreg-check", "compliance", "medical"),
        ("biotrial-vault", "compliance", "pharma"),
    ]
    for slug, tpl, expected_domain in checks:
        ok_csv, fail_csv = get_domain_sample_csvs(slug, tpl)
        r_ok = evaluate_domain_csv(slug, tpl, ok_csv)
        assert r_ok["domain"] == expected_domain and r_ok["passed"] is True, f"{slug} pass failed: {r_ok}"

        r_fail = evaluate_domain_csv(slug, tpl, fail_csv)
        assert r_fail["domain"] == expected_domain and r_fail["passed"] is False, f"{slug} fail-closed missed: {r_fail}"

    # Verify BioTrial server-side PHI email block specifically
    r_phi = evaluate_domain_csv("biotrial-vault", "compliance", "subject_id,note,status\nS1,test.patient@example.com,pass")
    assert r_phi["passed"] is False and r_phi.get("phi_blocked") is True

    # Verify FinAudit duplicate entry_id block specifically
    r_dup = evaluate_domain_csv("finaudit-desk", "finance", "entry_id,bank_cents,erp_cents\nTX-1,100,100\nTX-1,100,100")
    assert r_dup["passed"] is False and "TX-1" in r_dup.get("duplicate_ids", [])

    # 2. If running in signalforge-kit (examples/ present), execute every startup's own test_app.py!
    ex_dir = ROOT / "examples"
    startups_tested = 0
    if ex_dir.is_dir():
        for slug, _tpl, _dom in checks:
            tfile = ex_dir / slug / "test_app.py"
            assert tfile.is_file(), f"Missing per-startup test_app.py for {slug}"
            p = subprocess.run([sys.executable, str(tfile)], capture_output=True, text=True, timeout=45)
            assert p.returncode == 0, f"{slug}/test_app.py failed:\n{p.stdout}\n{p.stderr}"
            startups_tested += 1

    cert = hashlib.sha256(json.dumps({"domains": 5, "startups_tested": startups_tested}, sort_keys=True).encode()).hexdigest()
    print(f"[PASS] 65th Suite: All 5 Real Domain Engines + {startups_tested} Self-Contained Startup test_app.py verified! Cert: {cert[:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
