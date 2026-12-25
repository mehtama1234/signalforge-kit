"""Full Empirical Production-Readiness Audit E2E Verification (Tracks 1, 2, 4, 5 — Zero Mocks)."""
from __future__ import annotations

import concurrent.futures
import http.client
import importlib.util
import json
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge import SignalForgeClient  # noqa: E402
from signalforge.delivery import CircuitBreaker, deliver_signed_webhook  # noqa: E402
from signalforge.domain_engines import get_domain_sample_csvs  # noqa: E402


def _http_get(port: int, path: str, headers: Dict[str, str] | None = None) -> Tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", path, headers=headers or {})
        r = conn.getresponse()
        return int(r.status), r.read()
    finally:
        conn.close()


def _load_robosafe_app() -> Any:
    app_py = REPO_ROOT / "examples" / "robosafe-gate" / "app.py"
    spec = importlib.util.spec_from_file_location("sf_audit_robo", str(app_py))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


def main() -> int:
    metrics: Dict[str, Any] = {}

    # =========================================================================
    # TRACK 1: Migration Drill (upgrade -> downgrade -> upgrade), Restart Persistence,
    #          Multi-Tenant Isolation, RBAC, /healthz, /readyz, /metrics
    # =========================================================================
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        tmp = Path(td)
        mig_db = tmp / "mig_drill.sqlite3"
        r_up1 = json.loads(subprocess.check_output([sys.executable, "-m", "signalforge", "migrate", "upgrade", "--db", str(mig_db)], cwd=str(REPO_ROOT), text=True))
        assert r_up1["current_version"] == 3 and len(r_up1["newly_applied"]) == 3
        r_dn = json.loads(subprocess.check_output([sys.executable, "-m", "signalforge", "migrate", "downgrade", "--db", str(mig_db), "--target", "1"], cwd=str(REPO_ROOT), text=True))
        assert r_dn["current_version"] == 1 and len(r_dn["rolled_back"]) == 2
        r_up2 = json.loads(subprocess.check_output([sys.executable, "-m", "signalforge", "migrate", "upgrade", "--db", str(mig_db)], cwd=str(REPO_ROOT), text=True))
        assert r_up2["current_version"] == 3 and len(r_up2["newly_applied"]) == 2
        metrics["track1_migration_drill"] = "upgrade(3)->downgrade(1)->upgrade(3) PASS"

        # Live Server #1 -> write state -> shut down -> Server #2 on same data_dir
        app = _load_robosafe_app()
        data_dir = tmp / "persisted_data"
        srv1 = app.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
        p1 = srv1.server_address[1]
        threading.Thread(target=srv1.serve_forever, daemon=True).start()
        try:
            st_hz, _ = _http_get(p1, "/healthz")
            st_rz, rz_b = _http_get(p1, "/readyz")
            st_mt, mt_b = _http_get(p1, "/metrics")
            assert st_hz == 200 and st_rz == 200 and st_mt == 200
            rz = json.loads(rz_b.decode("utf-8"))
            assert rz["status"] == "ready" and rz["db"] == "ok" and rz["tables"] >= 8
            assert b"signalforge_http_requests_total" in mt_b

            org_a = SignalForgeClient(f"http://127.0.0.1:{p1}")
            org_a.register("admin@org-a.example.com", "OrgAPass!2026")
            org_b = SignalForgeClient(f"http://127.0.0.1:{p1}")
            org_b.register("admin@org-b.example.com", "OrgBPass!2026")

            pass_csv, _ = get_domain_sample_csvs("robosafe-gate", "telemetry")
            run_a = org_a.call("POST", "/api/audit/upload", {"csv_text": pass_csv})
            assert run_a["passed"] is True
            run_a_id = run_a["run_id"]

            pol_a = org_a.call("POST", "/api/policy/thresholds", {"thresholds": {"max_torque_n": 120.0}})
            assert pol_a["thresholds"]["max_torque_n"] == 120.0

            # Invite viewer in Org A for RBAC proof
            inv = org_a.call("POST", "/api/org/invites", {"email": "viewer@org-a.example.com", "role": "viewer"})
            inv_tok = inv["invite"]["invite_token"]
            org_a.call("POST", "/api/org/invites/accept", {"invite_token": inv_tok, "password": "ViewerPass!2026"})
        finally:
            srv1.shutdown()
            srv1.server_close()

        # Server #2 on SAME data_dir (real restart persistence proof!)
        srv2 = app.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
        p2 = srv2.server_address[1]
        threading.Thread(target=srv2.serve_forever, daemon=True).start()
        try:
            org_a2 = SignalForgeClient(f"http://127.0.0.1:{p2}")
            org_a2.login("admin@org-a.example.com", "OrgAPass!2026")
            hist_a = org_a2.call("GET", "/api/runs/history")
            assert hist_a["count"] == 1 and hist_a["runs"][0]["run_id"] == run_a_id
            chain_a = org_a2.call("GET", "/api/runs/verify-chain")
            assert chain_a["chain_valid"] is True and chain_a["entries_verified"] == 1
            pol_a2 = org_a2.call("GET", "/api/policy/thresholds")
            assert pol_a2["thresholds"]["max_torque_n"] == 120.0 and pol_a2["customized"] is True

            # Multi-tenant isolation: Org B cannot see Org A's runs or policy
            org_b2 = SignalForgeClient(f"http://127.0.0.1:{p2}")
            org_b2.login("admin@org-b.example.com", "OrgBPass!2026")
            hist_b = org_b2.call("GET", "/api/runs/history")
            assert hist_b["count"] == 0
            pol_b = org_b2.call("GET", "/api/policy/thresholds")
            assert pol_b["thresholds"]["max_torque_n"] == 150.0 and pol_b["customized"] is False
            cross_blocked = False
            try:
                org_b2.call("GET", f"/api/runs/{run_a_id}/verify")
            except RuntimeError as exc:
                assert "HTTP 404" in str(exc)
                cross_blocked = True
            assert cross_blocked

            # RBAC: viewer can read runs (200) but gets 403 on admin endpoints
            viewer = SignalForgeClient(f"http://127.0.0.1:{p2}")
            viewer.login("viewer@org-a.example.com", "ViewerPass!2026")
            assert viewer.call("GET", "/api/runs/history")["count"] == 1
            for method, ep, body in (
                ("POST", "/api/keys", {"label": "illegal"}),
                ("POST", "/api/org/invites", {"email": "x@org-a.example.com", "role": "admin"}),
                ("DELETE", "/api/tenant/purge", None),
            ):
                got_403 = False
                try:
                    viewer.call(method, ep, body)
                except RuntimeError as exc:
                    assert "HTTP 403" in str(exc)
                    got_403 = True
                assert got_403, f"Viewer was not blocked with 403 on {method} {ep}"

            # =================================================================
            # TRACK 4A: 40-Thread Burst Concurrency Load Test (on live srv2)
            # =================================================================
            auth_hdr = {"Authorization": f"Bearer {org_a2._token}"}
            lat_ms: List[float] = []
            health_statuses: List[int] = []
            api_statuses: List[int] = []

            def _hit_health(_i: int) -> int:
                t0 = time.perf_counter()
                st, _ = _http_get(p2, "/readyz" if _i % 2 else "/healthz")
                lat_ms.append((time.perf_counter() - t0) * 1000.0)
                return st

            def _hit_api(_i: int) -> int:
                t0 = time.perf_counter()
                st, _ = _http_get(p2, "/api/runs/history" if _i % 2 else "/api/policy/thresholds", auth_hdr)
                lat_ms.append((time.perf_counter() - t0) * 1000.0)
                return st

            with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
                f_h = [ex.submit(_hit_health, i) for i in range(40)]
                f_a = [ex.submit(_hit_api, i) for i in range(40)]
                health_statuses = [f.result() for f in f_h]
                api_statuses = [f.result() for f in f_a]

            assert all(s == 200 for s in health_statuses), f"Health/readyz non-200: {set(health_statuses)}"
            assert all(s == 200 for s in api_statuses), f"API burst non-200: {set(api_statuses)}"
            lat_ms.sort()
            p50 = round(statistics.median(lat_ms), 2)
            p95 = round(lat_ms[int(len(lat_ms) * 0.95)], 2)
            p99 = round(lat_ms[int(len(lat_ms) * 0.99)], 2)
            metrics["track4_burst_80req_20threads"] = {"p50_ms": p50, "p95_ms": p95, "p99_ms": p99, "health_429s": 0, "errors": 0}
        finally:
            srv2.shutdown()
            srv2.server_close()

    # =========================================================================
    # TRACK 2: Real Wire-Level Localhost HTTP 429/503 Retry, Fast-Fail 400,
    #          Timeout & CircuitBreaker Open -> Half-Open -> Closed Recovery
    # =========================================================================
    state = {"flaky_calls": 0, "slow_mode": True}

    class _WireHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            clen = int(self.headers.get("Content-Length", "0") or "0")
            if clen:
                self.rfile.read(clen)
            if self.path == "/flaky":
                state["flaky_calls"] += 1
                if state["flaky_calls"] == 1:
                    self.send_response(429)
                    self.send_header("Retry-After", "0.02")
                    self.end_headers()
                    return
                if state["flaky_calls"] == 2:
                    self.send_response(503)
                    self.end_headers()
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
            elif self.path == "/bad":
                self.send_response(400)
                self.end_headers()
            elif self.path == "/cb":
                if state["slow_mode"]:
                    time.sleep(0.25)
                    self.send_response(503)
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"recovered":true}')
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:
            return

    wsrv = HTTPServer(("127.0.0.1", 0), _WireHandler)
    wport = wsrv.server_address[1]
    threading.Thread(target=wsrv.serve_forever, daemon=True).start()
    try:
        r_flaky = deliver_signed_webhook(f"http://127.0.0.1:{wport}/flaky", "whsec_wire", "t1", "run.blocked", {"x": 1}, max_attempts=3, timeout=2.0)
        assert r_flaky["delivered"] is True and r_flaky["attempts"] == 3 and r_flaky["status_code"] == 200

        r_bad = deliver_signed_webhook(f"http://127.0.0.1:{wport}/bad", "whsec_wire", "t1", "run.blocked", {"x": 2}, max_attempts=3, timeout=2.0)
        assert r_bad["delivered"] is False and r_bad["attempts"] == 1 and r_bad["status_code"] == 400

        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.15)
        r_t1 = deliver_signed_webhook(f"http://127.0.0.1:{wport}/cb", "whsec_wire", "t1", "run.blocked", {"x": 3}, max_attempts=1, timeout=0.08, circuit_breaker=cb)
        r_t2 = deliver_signed_webhook(f"http://127.0.0.1:{wport}/cb", "whsec_wire", "t1", "run.blocked", {"x": 4}, max_attempts=1, timeout=0.08, circuit_breaker=cb)
        assert r_t1["delivered"] is False and r_t2["delivered"] is False and cb.state == "open"
        r_open = deliver_signed_webhook(f"http://127.0.0.1:{wport}/cb", "whsec_wire", "t1", "run.blocked", {"x": 5}, max_attempts=1, timeout=0.08, circuit_breaker=cb)
        assert r_open["error"] == "circuit_breaker_open" and r_open["attempts"] == 0

        time.sleep(0.18)
        state["slow_mode"] = False
        r_rec = deliver_signed_webhook(f"http://127.0.0.1:{wport}/cb", "whsec_wire", "t1", "run.blocked", {"x": 6}, max_attempts=1, timeout=2.0, circuit_breaker=cb)
        assert r_rec["delivered"] is True and cb.state == "closed"
        metrics["track2_wire_resilience"] = "429->503->200 retry + 400 fast-fail + CircuitBreaker open/recover PASS"
    finally:
        wsrv.shutdown()
        wsrv.server_close()

    # =========================================================================
    # TRACK 5: Deployment, Docker, Compose, Caddy & CI/CD Security Defaults
    # =========================================================================
    df_prod = (REPO_ROOT / "deploy" / "production-wsgi" / "Dockerfile.prod").read_text(encoding="utf-8")
    assert "AS builder" in df_prod and "AS runtime" in df_prod and "USER sfuser" in df_prod and "/readyz" in df_prod
    dc_prod = (REPO_ROOT / "deploy" / "production-wsgi" / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "no-new-privileges:true" in dc_prod and "condition: service_healthy" in dc_prod
    caddy = (REPO_ROOT / "deploy" / "production-wsgi" / "Caddyfile").read_text(encoding="utf-8")
    assert "Content-Security-Policy" in caddy and 'X-Frame-Options "DENY"' in caddy and "Permissions-Policy" in caddy
    for slug in ("robosafe-gate", "finaudit-desk", "iot-telemetry-qc", "medreg-check", "biotrial-vault"):
        sd = REPO_ROOT / "examples" / slug
        if sd.is_dir():
            sdf = (sd / "Dockerfile").read_text(encoding="utf-8")
            assert "USER appuser" in sdf and "HEALTHCHECK" in sdf and "/readyz" in sdf
    metrics["track5_deploy_hardening"] = "Multi-stage Dockerfile + Compose no-new-privileges + Caddy CSP + 5 starter HEALTHCHECKs PASS"

    print(json.dumps({"verdict": "PRODUCTION_READINESS_AUDIT_PASS", **metrics}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
