"""Verify all drop-in customer datasets in pilot-kit/datasets/ parse and trigger expected pass/fail verdicts."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "pilot-kit" / "datasets"


def read_rows(name: str) -> list[dict[str, str]]:
    p = DATASETS / name
    assert p.is_file(), f"Missing dataset: {p}"
    with p.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    # 1. RoboSafe fail vs pass
    r_fail = read_rows("robosafe_cell_b04_fail.csv")
    r_pass = read_rows("robosafe_cell_b04_pass.csv")
    assert any(float(r["torque_n"]) > 150.0 or float(r["estop_ms"]) > 50.0 for r in r_fail)
    assert all(float(r["torque_n"]) <= 150.0 and float(r["estop_ms"]) <= 50.0 for r in r_pass)

    # 2. FinAudit penny gap vs clean
    f_fail = read_rows("finaudit_q4_penny_gap.csv")
    f_pass = read_rows("finaudit_q4_clean.csv")
    assert any(round(float(r["bank_usd"]) - float(r["ledger_usd"]), 2) != 0.0 for r in f_fail)
    assert all(round(float(r["bank_usd"]) - float(r["ledger_usd"]), 2) == 0.0 for r in f_pass)

    # 3. BioTrial leaky PHI detection
    b_leak = read_rows("biotrial_site04_leaky_phi.csv")
    joined = " ".join(" ".join(r.values()) for r in b_leak)
    assert "@" in joined and re.search(r"\b\d{3}-\d{2}-\d{4}\b", joined)

    # 4. Docs present
    assert (ROOT / "pilot-kit" / "DEMO_SCRIPT_90S.md").is_file()
    assert (ROOT / "pilot-kit" / "LAUNCH_AND_PUBLISH.md").is_file()

    print("[PASS] All 5 pilot-kit customer datasets + 90s demo script + launch guide verified.")


if __name__ == "__main__":
    main()
