"""61st Suite — Property-Based Fuzzing (150 cases), p50/p95/p99 HTTP Latency SLA, OpenAPI 3.1 Security Headers & TPRM/RFP.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
Covers:
  1. Deterministic Property-Based Fuzzing (seed 20261216): 50 CSV fuzzes, 50 nested PII scrub fuzzes, 50 policy fuzzes
  2. Live HTTP Throughput & Latency SLA Benchmark (120 requests -> p50/p95/p99 ms, 0% errors)
  3. OpenAPI 3.1 Contract & Mandatory Security-Header Audit on 200, 401, and 404 responses
  4. TPRM Vendor Risk (`SubprocessorRegistry`) & Security RFP Responder (`answer_security_questionnaire` + signed ZIP binder)
"""
from __future__ import annotations

import hashlib
import http.client
import json
import random
import string
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge import SaaSApp, SignalForgeClient, TenantStore, parse_csv_rows
from signalforge.agent_guard import scrub_pii_value
from signalforge.attestation import verify_signed_zip_bytes
from signalforge.policy_engine import POLICY_PRESETS, evaluate_policy
from signalforge.rfp_responder import answer_security_questionnaire, build_rfp_binder_zip
from signalforge.tprm import SubprocessorRegistry


# ---------------------------------------------------------------------------
# 1. Deterministic Property-Based Fuzzing (150 randomized cases)
# ---------------------------------------------------------------------------
def test_property_based_fuzzing() -> Dict[str, Any]:
    rng = random.Random(20261216)

    # A. 50 randomized CSV fuzz inputs -> zero crashes, exact non-empty row count
    for i in range(50):
        sep = "\r\n" if i % 2 == 0 else "\n"
        nrows = rng.randint(1, 12)
        lines = ["item_id,note,status"]
        for r in range(nrows):
            note = f'"val, {rng.randint(1, 999)} — üñîçødé"' if r % 2 == 0 else f"plain_{r}"
            st = rng.choice(["pass", "fail", "PASS", "error"])
            lines.append(f"ID-{i}-{r},{note},{st}")
        parsed = parse_csv_rows(sep.join(lines))
        assert len(parsed) == nrows, f"CSV fuzz mismatch on iter {i}: {len(parsed)} != {nrows}"

    # B. 50 randomized nested PII trees -> ZERO raw email or SSN leaks!
    for i in range(50):
        user = "".join(rng.choices(string.ascii_lowercase, k=6))
        email = f"{user}{i}@clinic.org"
        ssn = f"{rng.randint(100,999)}-{rng.randint(10,99)}-{rng.randint(1000,9999)}"
        tree = {
            "meta": {"id": i, "tags": ["clean", f"contact {email}"]},
            "nested": [{"secret": f"patient ssn {ssn}", "score": 98.5}],
        }
        scrubbed, count = scrub_pii_value(tree)
        dump = json.dumps(scrubbed)
        assert email not in dump, f"Email leaked in fuzz iter {i}!"
        assert ssn not in dump, f"SSN leaked in fuzz iter {i}!"
        assert count >= 2

    # C. 50 randomized hostile workloads against FDA 524B strict policy -> fail-closed monotonicity
    pol = POLICY_PRESETS["fda-524b-strict"]
    for _ in range(50):
        cves = rng.choice([0, 0, 1, 3, None, "bad"])
        kevs = rng.choice([0, 0, 1, None])
        aprs = rng.choice([0, 1, 2, 3, None, "two"])
        chain = rng.choice([True, True, False, None])
        score = rng.choice([100, 95, 70, None, -5])
        wl = {"critical_cves": cves, "cisa_kev_hits": kevs, "approvers_count": aprs, "audit_chain_valid": chain, "readiness_score_100": score}
        ev = evaluate_policy(pol, wl)
        expected_ok = (cves == 0) and (kevs == 0) and isinstance(aprs, int) and aprs >= 2 and (chain is True) and isinstance(score, int) and score >= 95
        assert ev["allowed"] is expected_ok, f"Policy monotonicity breach for {wl}: got {ev['allowed']}, expected {expected_ok}"

    return {"csv_fuzz_cases": 50, "pii_fuzz_cases": 50, "policy_fuzz_cases": 50, "total_fuzz_cases": 150}


# ---------------------------------------------------------------------------
# 2. Live HTTP Throughput, p50/p95/p99 Latency SLA & OpenAPI Security Audit
# ---------------------------------------------------------------------------
def test_http_perf_sla_and_openapi_security() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = SaaSApp(slug="sla-bench", name="SLA Benchmark Desk", version="1.2.0")

        @app.route("POST", "/api/audit/upload", summary="Audit CSV")
        def upload_csv(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore):
            rows = parse_csv_rows(str(body.get("csv_text") or ""))
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), "sla_audit", {"rows": len(rows)}, {"passed": True}, True)
            return 200, {"ok": True, "run_id": rec["run_id"], "passed": True}

        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp) / "data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # OpenAPI 3.1 contract check
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                conn.request("GET", "/openapi.json")
                resp = conn.getresponse()
                spec = json.loads(resp.read().decode("utf-8"))
                hdrs = {k.lower(): v for k, v in resp.getheaders()}
                assert resp.status == 200 and spec["openapi"] == "3.1.0"
                assert "/healthz" in spec["paths"] and "/api/audit/upload" in spec["paths"]
                assert hdrs.get("x-content-type-options") == "nosniff"
                assert hdrs.get("x-frame-options") == "SAMEORIGIN"
                assert "referrer-policy" in hdrs and "x-request-id" in hdrs

                # Verify security headers ALSO present on 401 and 404 responses!
            finally:
                conn.close()
            for probe_path, exp_statuses in (("/api/runs/history", (401,)), ("/nonexistent-route-xyz", (401, 404))):
                c2 = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                try:
                    c2.request("GET", probe_path)
                    er = c2.getresponse()
                    er.read()
                    eh = {k.lower(): v for k, v in er.getheaders()}
                    assert er.status in exp_statuses, f"Expected {exp_statuses} on {probe_path}, got {er.status}"
                    assert eh.get("x-content-type-options") == "nosniff"
                    assert eh.get("x-frame-options") == "SAMEORIGIN"
                    assert "x-request-id" in eh
                finally:
                    c2.close()

            # Register & benchmark 120 live HTTP requests
            cli = SignalForgeClient(f"http://127.0.0.1:{port}")
            cli.register("bench@sla.example.com", "BenchPass!2026")
            latencies_ms: List[float] = []
            t_all = time.perf_counter()
            for i in range(120):
                ts = time.perf_counter()
                if i % 3 == 0:
                    assert cli.healthz()["status"] == "ok"
                elif i % 3 == 1:
                    res = cli.call("POST", "/api/audit/upload", {"csv_text": f"id,status\nB{i},pass"})
                    assert res["ok"] is True
                else:
                    hist = cli.run_history()
                    assert isinstance(hist.get("runs"), list)
                latencies_ms.append((time.perf_counter() - ts) * 1000.0)
            total_s = time.perf_counter() - t_all
            latencies_ms.sort()
            p50 = round(latencies_ms[int(len(latencies_ms) * 0.50)], 2)
            p95 = round(latencies_ms[int(len(latencies_ms) * 0.95)], 2)
            p99 = round(latencies_ms[int(len(latencies_ms) * 0.99)], 2)
            rps = round(len(latencies_ms) / max(0.001, total_s), 1)
            assert p95 < 250.0, f"p95 latency SLA breached: {p95}ms >= 250ms"

            return {"requests": 120, "p50_ms": p50, "p95_ms": p95, "p99_ms": p99, "rps": rps, "security_headers_verified": True}
        finally:
            srv.shutdown()
            srv.server_close()


# ---------------------------------------------------------------------------
# 3. TPRM Vendor Risk & Security RFP Responder Mutation Tests
# ---------------------------------------------------------------------------
def test_tprm_and_rfp_mutations() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        reg = SubprocessorRegistry(Path(tmp) / "tprm.sqlite3")
        try:
            reg.register_vendor("aws_eu", "AWS Frankfurt", region="eu-central-1", dpa_signed=True, baa_signed=True, soc2_status="certified", risk_tier="LOW")
            reg.register_vendor("shadow_ai", "Unvetted AI Vendor", region="us-east-1", dpa_signed=False, baa_signed=False, soc2_status="none", risk_tier="HIGH")

            # Audit with strict BAA + EU region requirement -> MUST flag shadow_ai!
            audit = reg.audit_compliance(required_region="eu-central-1", require_baa=True, require_dpa=True)
            assert audit["passed"] is False and audit["verdict"] == "NON_COMPLIANT" and len(audit["violations"]) >= 1

            # Suspend non-compliant vendor -> re-audit passes cleanly!
            reg.suspend_vendor("shadow_ai", reason="Missing BAA & DPA")
            audit2 = reg.audit_compliance(required_region="eu-central-1", require_baa=True, require_dpa=True)
            assert audit2["passed"] is True and audit2["verdict"] == "COMPLIANT"

            pdf = reg.export_schedule_pdf()
            assert pdf.startswith(b"%PDF-1.4") and len(pdf) > 400
        finally:
            reg.close()

    # Security RFP Responder: known questions auto-answered, unknown fails safe to MANUAL_REVIEW_REQUIRED
    rfp = answer_security_questionnaire(
        [
            "How do you encrypt data and manage JWT key rotation?",
            "Do you support 21 CFR Part 11 immutable audit hash chains?",
            "What is the exact lunar orbit schedule of your CEO's dog?",
        ],
        prospect_org="Zurich MedTech Security",
    )
    assert rfp["auto_answered_verified"] >= 2 and rfp["manual_review_required"] >= 1
    binder_zip = build_rfp_binder_zip(rfp)
    assert verify_signed_zip_bytes(binder_zip)["verified"] is True

    return {"tprm_noncompliant_caught": True, "rfp_fail_safe_manual_review": True, "rfp_zip_verified": True}


def main() -> int:
    report = {
        "schema": "signalforge.property_fuzz_sla_certificate.v1",
        "property_fuzzing": test_property_based_fuzzing(),
        "http_perf_sla_openapi": test_http_perf_sla_and_openapi_security(),
        "tprm_and_rfp": test_tprm_and_rfp_mutations(),
    }
    report["verdict"] = "PROPERTY_FUZZ_SLA_PASS"
    report["certificate_sha256"] = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    sla = report["http_perf_sla_openapi"]
    print(
        f"[PASS] 61st Suite: 150 Property-Fuzz Cases, HTTP SLA (120 reqs, p50={sla['p50_ms']}ms, "
        f"p95={sla['p95_ms']}ms, {sla['rps']} req/s), OpenAPI 3.1 Security Headers & TPRM/RFP verified! "
        f"Cert: {report['certificate_sha256'][:16]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
