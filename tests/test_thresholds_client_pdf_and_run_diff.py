"""68th Suite: Per-Tenant Configurable Domain Thresholds, Client-Side PDF 1.4 Generator & Run-to-Run Diff Inspector."""
from __future__ import annotations

import sys
import tempfile
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge import SaaSApp, SignalForgeClient  # noqa: E402
from signalforge.domain_engines import evaluate_domain_csv, get_domain_sample_csvs  # noqa: E402
from signalforge.gtm import build_workbench_html  # noqa: E402


def main() -> int:
    # 1. Verify configurable thresholds across all 5 vertical domain engines + deterministic policy_sha256
    robo_pass, _ = get_domain_sample_csvs("robosafe-gate", "telemetry")
    r_def = evaluate_domain_csv("robosafe-gate", "telemetry", robo_pass)
    r_strict = evaluate_domain_csv("robosafe-gate", "telemetry", robo_pass, thresholds={"max_torque_n": 110.0})
    assert r_def["passed"] is True and r_strict["passed"] is False
    assert r_def["policy_sha256"] != r_strict["policy_sha256"]

    _, fin_fail = get_domain_sample_csvs("finaudit-desk", "finance")
    f_def = evaluate_domain_csv("finaudit-desk", "finance", fin_fail)
    f_tol = evaluate_domain_csv("finaudit-desk", "finance", fin_fail, thresholds={"max_variance_cents": 5})
    assert f_def["passed"] is False and f_tol["passed"] is True

    cold_iot_csv = "node_id,temp_c,fw_ver\nFREEZER-01,-20.2,3.1\nFREEZER-02,-19.8,3.1"
    i_def = evaluate_domain_csv("iot-telemetry-qc", "telemetry", cold_iot_csv)
    i_cold = evaluate_domain_csv("iot-telemetry-qc", "telemetry", cold_iot_csv, thresholds={"target_temp_c": -20.0, "max_drift_c": 1.5})
    assert i_def["passed"] is False and i_cold["passed"] is True

    med_pass, _ = get_domain_sample_csvs("medreg-check", "compliance")
    m_def = evaluate_domain_csv("medreg-check", "compliance", med_pass)
    m_strict = evaluate_domain_csv("medreg-check", "compliance", med_pass, thresholds={"max_thermal_c": 38.5})
    assert m_def["passed"] is True and m_strict["passed"] is False

    pharma_90_csv = "subject_id,dob,lab_score,status\nS1,[REDACTED],95,pass\nS2,[REDACTED],94,pass\nS3,[REDACTED],96,pass\nS4,[REDACTED],92,pass\nS5,[REDACTED],91,pass\nS6,[REDACTED],93,pass\nS7,[REDACTED],90,pass\nS8,[REDACTED],97,pass\nS9,[REDACTED],98,pass\nS10,[REDACTED],60,fail"
    p_def = evaluate_domain_csv("biotrial-vault", "compliance", pharma_90_csv)
    p_strict = evaluate_domain_csv("biotrial-vault", "compliance", pharma_90_csv, thresholds={"min_pass_rate_pct": 95.0})
    assert p_def["passed"] is True and p_strict["passed"] is False

    # 2. Live SaaSApp /api/policy/thresholds persistence + strict cross-tenant isolation
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        app = SaaSApp(slug="robosafe-gate", name="RoboSafe Gate", version="1.8.0")
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(td))
        port = srv.server_address[1]
        base = f"http://127.0.0.1:{port}"
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            c_a = SignalForgeClient(base)
            c_a.register("engA@cobot-a.example.com", "CobotPass!2026")
            c_b = SignalForgeClient(base)
            c_b.register("engB@cobot-b.example.com", "CobotPass!2026")

            g0 = c_a.call("GET", "/api/policy/thresholds")
            assert g0["ok"] is True and g0["thresholds"]["max_torque_n"] == 150.0 and g0["customized"] is False

            p1 = c_a.call("POST", "/api/policy/thresholds", {"thresholds": {"max_torque_n": 120.0, "max_speed_mms": 200.0}})
            assert p1["ok"] is True and p1["policy_sha256"] != g0["policy_sha256"]

            g1 = c_a.call("GET", "/api/policy/thresholds")
            assert g1["thresholds"]["max_torque_n"] == 120.0 and g1["customized"] is True

            # Tenant B must remain completely isolated with default 150.0 N wall
            gb = c_b.call("GET", "/api/policy/thresholds")
            assert gb["thresholds"]["max_torque_n"] == 150.0 and gb["customized"] is False
        finally:
            srv.shutdown()
            srv.server_close()

    # 3. Verify client-side PDF 1.4 builder & JSON evidence bundle in signal-desk.js
    sd_js = (REPO_ROOT / "signalforge" / "ui" / "signal-desk.js").read_text(encoding="utf-8")
    for tok in ("function buildClientPdf", "%PDF-1.4", "function downloadJsonBundle", "buildClientPdf, downloadJsonBundle"):
        assert tok in sd_js, f"signal-desk.js missing {tok}"

    # 4. Verify all 5 workbenches & exported GitHub Pages previews include threshold drawer, smart PDF & run diff inspector
    verticals = [
        ("robosafe-gate", "RoboSafe Gate", "telemetry", "thr_max_torque_n"),
        ("finaudit-desk", "FinAudit Desk", "finance", "thr_max_variance_cents"),
        ("iot-telemetry-qc", "IoT Telemetry QC", "telemetry", "thr_target_temp_c"),
        ("medreg-check", "MedReg Check", "compliance", "thr_max_thermal_c"),
        ("biotrial-vault", "BioTrial Vault", "compliance", "thr_min_pass_rate_pct"),
    ]
    previews_root = REPO_ROOT / "docs" / "previews"
    for slug, name, tpl, inp_id in verticals:
        html = build_workbench_html(slug, name, tpl)
        for tok in ("thresholdDrawer", inp_id, "saveThresholds", "runDiffHost", "compareRunDiff", "downloadSmartPdf", "downloadSmartZip"):
            assert tok in html, f"{slug} workbench missing {tok}"
        if previews_root.is_dir():
            p_html = (previews_root / slug / "index.html").read_text(encoding="utf-8")
            for tok in ("thresholdDrawer", inp_id, "saveThresholds", "runDiffHost", "compareRunDiff", "buildClientPdf"):
                assert tok in p_html, f"GitHub Pages preview {slug}/index.html missing {tok}"

    print("[PASS] 68th Suite: Per-Tenant Configurable Domain Thresholds (Tenant-Isolated), Client-Side PDF 1.4 & Run-to-Run Diff Inspector verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
