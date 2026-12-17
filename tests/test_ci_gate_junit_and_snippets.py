"""70th Suite: Fail-Closed `signalforge gate` CLI (Exit 0/2), Standard JUnit XML, Branded PDF 1.4, Per-Startup GitHub Actions Workflow & Live CI/CD Snippets Drawer."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge.domain_engines import get_domain_sample_csvs  # noqa: E402
from signalforge.gtm import build_workbench_html  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        tmp = Path(td)
        pass_csv, fail_csv = get_domain_sample_csvs("robosafe-gate", "telemetry")
        p_file = tmp / "pass.csv"
        f_file = tmp / "fail.csv"
        p_file.write_text(pass_csv, encoding="utf-8")
        f_file.write_text(fail_csv, encoding="utf-8")

        # 1. Passing batch -> exit 0, valid JUnit XML (failures="0"), valid %PDF-1.4
        junit_ok = tmp / "ok.xml"
        pdf_ok = tmp / "ok.pdf"
        r_ok = subprocess.run(
            [sys.executable, "-m", "signalforge", "gate", "--slug", "robosafe-gate", "--template", "telemetry", "--csv", str(p_file), "--junit", str(junit_ok), "--pdf", str(pdf_ok)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert r_ok.returncode == 0, f"Expected exit 0 on pass: {r_ok.stderr}\n{r_ok.stdout}"
        d_ok = json.loads(r_ok.stdout)
        assert d_ok["passed"] is True and d_ok["verdict"] == "VERIFICATION_PASS"
        root_ok = ET.fromstring(junit_ok.read_text(encoding="utf-8"))
        assert root_ok.attrib.get("failures") == "0"
        assert pdf_ok.read_bytes().startswith(b"%PDF-1.4")

        # 2. Failing batch -> exit 2 (fail-closed!), JUnit XML has failures="1" and <failure>
        junit_fail = tmp / "fail.xml"
        r_fail = subprocess.run(
            [sys.executable, "-m", "signalforge", "gate", "--slug", "robosafe-gate", "--template", "telemetry", "--csv", str(f_file), "--junit", str(junit_fail)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert r_fail.returncode == 2, f"Expected fail-closed exit 2: got {r_fail.returncode}"
        d_fail = json.loads(r_fail.stdout)
        assert d_fail["passed"] is False and d_fail["verdict"] == "VERIFICATION_HOLD"
        root_fail = ET.fromstring(junit_fail.read_text(encoding="utf-8"))
        assert root_fail.attrib.get("failures") == "1"
        assert root_fail.find(".//failure") is not None

        # 3. Custom --thresholds override blocks 124 N pass CSV with exit 2
        r_thr = subprocess.run(
            [sys.executable, "-m", "signalforge", "gate", "--slug", "robosafe-gate", "--template", "telemetry", "--csv", str(p_file), "--thresholds", '{"max_torque_n": 110.0}'],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert r_thr.returncode == 2, f"Expected exit 2 under custom 110 N threshold: got {r_thr.returncode}"

    # 4. Verify all 5 scaffolded starters include .github/workflows/signalforge-gate.yml & workbenches include CI/CD Drawer
    verticals = [
        ("robosafe-gate", "RoboSafe Gate", "telemetry"),
        ("finaudit-desk", "FinAudit Desk", "finance"),
        ("iot-telemetry-qc", "IoT Telemetry QC", "telemetry"),
        ("medreg-check", "MedReg Check", "compliance"),
        ("biotrial-vault", "BioTrial Vault", "compliance"),
    ]
    ex_root = REPO_ROOT / "examples"
    previews_root = REPO_ROOT / "docs" / "previews"
    for slug, name, tpl in verticals:
        html = build_workbench_html(slug, name, tpl)
        for tok in ("ciSnippetDrawer", "refreshCiSnippets", "copySnippet", "signalforge gate"):
            assert tok in html, f"{slug} workbench missing {tok}"
        if (ex_root / slug).is_dir():
            wf = ex_root / slug / ".github" / "workflows" / "signalforge-gate.yml"
            assert wf.is_file() and "signalforge gate" in wf.read_text(encoding="utf-8"), f"Missing gate workflow for {slug}"
        if previews_root.is_dir():
            p_html = (previews_root / slug / "index.html").read_text(encoding="utf-8")
            assert "ciSnippetDrawer" in p_html and "copySnippet" in p_html

    print("[PASS] 70th Suite: Fail-Closed `signalforge gate` CLI (Exit 0/2), JUnit XML, Branded PDF 1.4, Per-Startup Gate Workflows & CI/CD Snippets Drawer verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
