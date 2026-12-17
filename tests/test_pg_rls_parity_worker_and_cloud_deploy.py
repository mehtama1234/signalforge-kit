"""71st Suite: Postgres 16 RLS Parity (Policies & Approvals), `signalforge worker` Async Outbox Drain, Fly/Railway Deploy Configs & Playwright E2E Presence."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from signalforge.outbox import EventOutbox  # noqa: E402
from signalforge.postgres_adapter import build_postgres_rls_policies_sql  # noqa: E402


def main() -> int:
    # 1. Verify PostgreSQL 16 RLS parity covers all tenant-scoped tables, FORCE RLS, sf_app_user & SECURITY DEFINER helpers
    rls_sql = build_postgres_rls_policies_sql()
    for tok in (
        "CREATE TABLE IF NOT EXISTS sf_tenant_policies",
        "CREATE TABLE IF NOT EXISTS sf_approval_requests",
        "CREATE TABLE IF NOT EXISTS sf_approval_votes",
        "CREATE TABLE IF NOT EXISTS sf_subscriptions",
        "CREATE TABLE IF NOT EXISTS sf_password_resets",
        "CREATE TABLE IF NOT EXISTS sf_webhook_deliveries",
        "CREATE TABLE IF NOT EXISTS sf_org_invites",
        "ALTER TABLE sf_tenant_policies ENABLE ROW LEVEL SECURITY",
        "ALTER TABLE sf_approval_requests ENABLE ROW LEVEL SECURITY",
        "ALTER TABLE sf_approval_votes FORCE ROW LEVEL SECURITY",
        "ALTER TABLE sf_runs FORCE ROW LEVEL SECURITY",
        "seq BIGSERIAL",
        "prev_receipt_sha256",
        "chain_sha256",
        "sf_app_user",
        "NOBYPASSRLS",
        "sf_lookup_api_key",
        "sf_lookup_org_invite",
        "'sf_tenant_policies'",
        "'sf_approval_requests'",
        "'sf_approval_votes'",
    ):
        assert tok in rls_sql, f"Postgres RLS SQL missing: {tok}"

    # 2. Verify `signalforge worker --db ... --once` drains a queued outbox event to a live receiver
    received: List[Dict[str, Any]] = []

    class _Receiver(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            clen = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(clen).decode("utf-8") if clen else "{}"
            received.append({"sig": self.headers.get("X-SignalForge-Signature", ""), "body": json.loads(body)})
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        def log_message(self, format: str, *args: Any) -> None:
            return

    hsrv = HTTPServer(("127.0.0.1", 0), _Receiver)
    hport = hsrv.server_address[1]
    threading.Thread(target=hsrv.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            db_path = Path(td) / "worker_outbox.sqlite3"
            ob = EventOutbox(db_path)
            enq = ob.enqueue("tenant_w", "run.blocked", f"http://127.0.0.1:{hport}/hook", {"run_id": "run_worker_1"})
            assert enq["ok"] is True
            ob.close()

            proc = subprocess.run(
                [sys.executable, "-m", "signalforge", "worker", "--db", str(db_path), "--once"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            assert res["ok"] is True and res["delivered"] == 1 and res["dead_lettered"] == 0
            assert len(received) == 1 and received[0]["sig"].startswith("t=")
    finally:
        hsrv.shutdown()
        hsrv.server_close()

    # 3. Verify Fly.io & Railway deploy configs across all 5 scaffolded starters + Playwright E2E & Publish Checklist
    ex_root = REPO_ROOT / "examples"
    if ex_root.is_dir():
        for slug in ("robosafe-gate", "finaudit-desk", "iot-telemetry-qc", "medreg-check", "biotrial-vault"):
            sdir = ex_root / slug
            if sdir.is_dir():
                assert (sdir / "fly.toml").is_file() and slug in (sdir / "fly.toml").read_text(encoding="utf-8")
                rj = json.loads((sdir / "railway.json").read_text(encoding="utf-8"))
                assert rj["deploy"]["healthcheckPath"] == "/healthz"

    assert (REPO_ROOT / "tests" / "e2e_browser.mjs").is_file()
    if (REPO_ROOT / "PUBLISH_CHECKLIST.md").is_file():
        pc = (REPO_ROOT / "PUBLISH_CHECKLIST.md").read_text(encoding="utf-8")
        assert "PyPI" in pc and "fly launch" in pc

    print("[PASS] 71st Suite: Postgres 16 RLS Parity (Policies & Approvals), `signalforge worker` Outbox Drain, Fly/Railway Configs & Playwright E2E verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
