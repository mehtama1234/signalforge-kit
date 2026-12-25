"""59th Suite — Enterprise Subsystems Chaos, Mutation & Cross-Language Live Node.js SDK E2E Verification.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
Covers:
  1. Live Cross-Language Node.js E2E Execution of `signalforge/sdk.mjs` against a real Python `SaaSApp` HTTP server
  2. KeyRing Zero-Downtime 3x Rotation & Compromised-Key Revocation Chaos
  3. Event Outbox Idempotency, Downstream Outage Simulation & Dead-Letter Queue (DLQ) Replay
  4. Legal Hold Fail-Closed Protection + Retention Cold-Archive 1-Byte Tamper Mutation Test
  5. AI Agent Guardrails Mutation Test (Denied Tool, PII Scrubbing, Spend-Cap Enforcement)
  6. Integer-Cent Billing Ledger Idempotency (Zero Double-Charge) & PDF 1.4 Statement Verification
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge import SaaSApp, TenantStore, parse_csv_rows
from signalforge.agent_guard import AgentPolicyGuard
from signalforge.attestation import verify_signed_zip_bytes
from signalforge.billing_ledger import export_invoice_pdf, generate_monthly_statement, record_billable_usage
from signalforge.keys import KeyRing
from signalforge.outbox import EventOutbox
from signalforge.retention import get_legal_hold, run_retention_sweep, set_legal_hold


# ---------------------------------------------------------------------------
# 1. Live Cross-Language Node.js E2E Execution of signalforge/sdk.mjs
# ---------------------------------------------------------------------------
def test_live_nodejs_sdk_e2e() -> Dict[str, Any]:
    node_bin = shutil.which("node")
    if not node_bin:
        return {"skipped": True, "reason": "node_not_installed"}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        app = SaaSApp(slug="js-sdk-e2e", name="JS SDK E2E Desk", version="1.0.0")

        @app.route("POST", "/api/audit/upload", summary="Audit CSV")
        def upload_csv(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore):
            rows = parse_csv_rows(str(body.get("csv_text") or ""))
            passed = all((r.get("status") or "pass").lower() == "pass" for r in rows)
            rec = store.record_run(str(claims["tenant_id"]), str(claims["sub"]), "js_audit", {"rows": len(rows)}, {"passed": passed}, passed)
            return 200, {"ok": True, "run_id": rec["run_id"], "passed": passed, "receipt_sha256": rec["receipt_sha256"]}

        srv = app.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            sdk_url = (ROOT / "signalforge" / "sdk.mjs").resolve().as_uri()
            js_script = tmp_path / "e2e_client.mjs"
            js_script.write_text(
                f"""import {{ SignalForgeClient }} from "{sdk_url}";

const base = "http://127.0.0.1:{port}";
const cli = new SignalForgeClient(base);

const hz = await cli.healthz();
if (hz.status !== "ok") throw new Error("healthz_failed");

const reg = await cli.register("node@sdk.example.com", "NodePass!2026");
if (!reg.token) throw new Error("register_no_token");

const log = await cli.login("node@sdk.example.com", "NodePass!2026");
if (!log.token) throw new Error("login_no_token");

const keyRes = await cli.createApiKey("Node CI Key");
const kobj = keyRes.key || keyRes;
if (!kobj.api_key || !kobj.key_id) throw new Error("create_key_failed");

const listRes = await cli.listApiKeys();
if (!(listRes.keys || []).some(k => k.key_id === kobj.key_id)) throw new Error("list_keys_missing");

const keyCli = new SignalForgeClient(base, {{ apiKey: kobj.api_key }});
const up = await keyCli.call("POST", "/api/audit/upload", {{ csv_text: "id,status\\nN1,pass\\nN2,pass" }});
if (!up.ok || !up.passed) throw new Error("upload_failed");

const hist = await keyCli.runHistory();
if (!(hist.runs || []).some(r => r.run_id === up.run_id)) throw new Error("history_missing");

const pdf = await keyCli.downloadBytes("/api/export.pdf");
const head = new TextDecoder().decode(pdf.slice(0, 8));
if (!head.startsWith("%PDF-1.4")) throw new Error("bad_pdf_header:" + head);

await cli.revokeApiKey(kobj.key_id);
let revokedBlocked = false;
try {{
  await keyCli.runHistory();
}} catch (err) {{
  if (String(err).includes("HTTP 401")) revokedBlocked = true;
}}
if (!revokedBlocked) throw new Error("revoked_key_not_blocked");

console.log(JSON.stringify({{ ok: true, pdf_bytes: pdf.length, run_id: up.run_id }}));
""",
                encoding="utf-8",
            )
            proc = subprocess.run([node_bin, str(js_script)], capture_output=True, text=True, timeout=30)
            assert proc.returncode == 0, f"Node.js SDK E2E failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
            out = json.loads(proc.stdout.strip().splitlines()[-1])
            assert out["ok"] is True and out["pdf_bytes"] > 400
            return {"skipped": False, "node_e2e_passed": True, "pdf_bytes": out["pdf_bytes"]}
        finally:
            srv.shutdown()
            srv.server_close()


# ---------------------------------------------------------------------------
# 2. KeyRing Zero-Downtime 3x Rotation & Compromised-Key Revocation Chaos
# ---------------------------------------------------------------------------
def test_keyring_rotation_and_revocation_chaos() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        kr = KeyRing(Path(tmp) / "keys.sqlite3")
        try:
            k1 = kr.ensure_active_key("jwt")
            t1 = kr.sign_jwt({"sub": "u1@corp.example.com", "tenant_id": "t1"})
            k2 = kr.rotate_key("jwt")
            t2 = kr.sign_jwt({"sub": "u2@corp.example.com", "tenant_id": "t1"})
            k3 = kr.rotate_key("jwt")
            t3 = kr.sign_jwt({"sub": "u3@corp.example.com", "tenant_id": "t1"})

            # Zero-downtime: all 3 tokens verify before revocation
            assert kr.verify_jwt(t1) is not None
            assert kr.verify_jwt(t2) is not None
            assert kr.verify_jwt(t3) is not None

            # Chaos: compromise & revoke k1 -> t1 MUST fail closed immediately, t2 & t3 keep working!
            kr.revoke_key(k1["kid"])
            assert kr.verify_jwt(t1) is None
            assert kr.verify_jwt(t2) is not None
            assert kr.verify_jwt(t3) is not None

            # Webhook signing + 1-char tamper rejection
            payload = b'{"event":"run.completed","run_id":"r1"}'
            signed = kr.sign_webhook(payload)
            sig_hdr = signed["signature"]
            assert kr.verify_webhook(payload, sig_hdr) is True
            bad_hdr = sig_hdr[:-1] + ("0" if sig_hdr[-1] != "0" else "1")
            assert kr.verify_webhook(payload, bad_hdr) is False
        finally:
            kr.close()
    return {"rotations": 3, "zero_downtime_verified": True, "revoked_key_blocked": True}


# ---------------------------------------------------------------------------
# 3. Event Outbox Idempotency, Outage Simulation & DLQ Replay Chaos
# ---------------------------------------------------------------------------
def test_outbox_dlq_replay_chaos() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db = Path(tmp) / "outbox.sqlite3"
        ob = EventOutbox(db)
        kr = KeyRing(db)
        try:
            e1 = ob.enqueue("t1", "run.completed", "https://hooks.example/rx", {"run_id": "r1"}, idempotency_key="idem-exact-1", max_attempts=2)
            e1_dup = ob.enqueue("t1", "run.completed", "https://hooks.example/rx", {"run_id": "r1"}, idempotency_key="idem-exact-1", max_attempts=2)
            assert e1["deduplicated"] is False and e1_dup["deduplicated"] is True and e1["event_id"] == e1_dup["event_id"]

            # Simulate persistent downstream outage -> exhausts max_attempts=2 -> dead_letter
            def failing_transport(_url: str, _body: bytes, _hdrs: Dict[str, str]):
                return 503, "downstream_unavailable"

            b1 = ob.process_batch(keyring=kr, now_ts=time.time() + 1, transport=failing_transport)
            assert b1["retried"] == 1
            b2 = ob.process_batch(keyring=kr, now_ts=time.time() + 60, transport=failing_transport)
            assert b2["dead_lettered"] == 1

            # Replay from DLQ once downstream recovers -> delivers cleanly with signed headers!
            rep = ob.replay_dead_letter(e1["event_id"])
            assert rep["ok"] is True

            captured_hdrs: Dict[str, str] = {}

            def healthy_transport(_url: str, body: bytes, hdrs: Dict[str, str]):
                captured_hdrs.update(hdrs)
                assert kr.verify_webhook(body, hdrs.get("X-SignalForge-Signature", "")) is True
                return 200, "accepted"

            b3 = ob.process_batch(keyring=kr, now_ts=time.time() + 120, transport=healthy_transport)
            assert b3["delivered"] == 1 and "X-SignalForge-Signature" in captured_hdrs
        finally:
            kr.close()
            ob.close()
    return {"idempotency_verified": True, "dlq_exhausted_and_replayed": True}


# ---------------------------------------------------------------------------
# 4. Legal Hold Fail-Closed Mutation + Cold Retention Archive Tamper Test
# ---------------------------------------------------------------------------
def test_legal_hold_and_retention_mutation() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        db = tmp_path / "ret.sqlite3"
        store = TenantStore(db)
        store.record_run("t_hold", "qa@corp.example.com", "audit", {"n": 1}, {"passed": True}, True)
        # Backdate run by 400 days so it is eligible for retention purge
        conn = sqlite3.connect(str(db))
        conn.execute("UPDATE sf_runs SET created_at = ? WHERE tenant_id = 't_hold'", (time.time() - 400 * 86400,))
        conn.commit()
        conn.close()
        store._conn.close()

        # Enable Legal Hold -> retention sweep MUST raise PermissionError (fail-closed!)
        set_legal_hold(db, "t_hold", True, "FDA Inspection Pending", "legal@corp.example.com")
        assert get_legal_hold(db, "t_hold")["legal_hold_active"] is True
        hold_blocked = False
        try:
            run_retention_sweep(db, "t_hold", max_age_days=90, archive_dir=tmp_path / "archives")
        except PermissionError as exc:
            assert "tenant_under_legal_hold" in str(exc)
            hold_blocked = True
        assert hold_blocked, "Legal hold failed to block retention sweep!"

        # Release Legal Hold -> sweep archives to verified cold ZIP & purges cleanly
        set_legal_hold(db, "t_hold", False, "Inspection Closed", "legal@corp.example.com")
        sweep_res = run_retention_sweep(db, "t_hold", max_age_days=90, archive_dir=tmp_path / "archives")
        assert sweep_res["pruned_count"] == 1
        arc_zip = Path(sweep_res["archive_zip"])
        raw_zip = arc_zip.read_bytes()
        assert verify_signed_zip_bytes(raw_zip)["verified"] is True

        # Mutant: flip 1 byte inside archived_runs.json -> MUST detect TAMPER_DETECTED!
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "archived_runs.json":
                    mut = bytearray(data)
                    mut[10] ^= 0x01
                    data = bytes(mut)
                zout.writestr(item, data)
        m = verify_signed_zip_bytes(buf.getvalue())
        assert m["verified"] is False and m["verdict"] == "TAMPER_DETECTED"
    return {"legal_hold_blocked_purge": True, "cold_archive_tamper_killed": True}


# ---------------------------------------------------------------------------
# 5. AI Agent Guardrails Mutation Test (Denied Tool, PII Scrub, Budget Cap)
# ---------------------------------------------------------------------------
def test_agent_guard_mutations() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        guard = AgentPolicyGuard(Path(tmp) / "agent.sqlite3")
        try:
            guard.set_policy(
                "agent-prod-1",
                tenant_id="t1",
                allowed_tools=["audit_csv"],
                denied_tools=["shell_exec"],
                max_calls_per_window=10,
                max_cost_cents_per_window=25,
                require_pii_scrub=True,
            )
            # Mutant A: Denied tool MUST be blocked
            r_deny = guard.authorize_and_record("agent-prod-1", "shell_exec", {"cmd": "rm -rf /"}, estimated_cost_cents=1)
            assert r_deny["allowed"] is False

            # Mutant B: Raw PII MUST be scrubbed
            r_ok = guard.authorize_and_record(
                "agent-prod-1",
                "audit_csv",
                {"note": "Contact patient@example.com SSN 123-45-6789"},
                estimated_cost_cents=15,
            )
            assert r_ok["allowed"] is True
            assert r_ok["pii_redactions"] >= 2
            assert "patient@example.com" not in json.dumps(r_ok["scrubbed_arguments"])
            assert "123-45-6789" not in json.dumps(r_ok["scrubbed_arguments"])

            # Mutant C: Over-budget call (15 + 15 = 30 > 25 cents) MUST be blocked!
            r_budget = guard.authorize_and_record("agent-prod-1", "audit_csv", {"note": "second"}, estimated_cost_cents=15)
            assert r_budget["allowed"] is False
        finally:
            guard.close()
    return {"denied_tool_blocked": True, "pii_scrubbed": True, "budget_cap_enforced": True}


# ---------------------------------------------------------------------------
# 6. Integer-Cent Billing Ledger Idempotency & PDF 1.4 Statement Verification
# ---------------------------------------------------------------------------
def test_billing_ledger_precision_and_idempotency() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db = Path(tmp) / "billing.sqlite3"
        u1 = record_billable_usage(db, "t_bill", "csv_audit", 10, period_ym="2026-12", idempotency_key="bill-idem-1")
        u1_dup = record_billable_usage(db, "t_bill", "csv_audit", 10, period_ym="2026-12", idempotency_key="bill-idem-1")
        assert u1["deduplicated"] is False and u1_dup["deduplicated"] is True

        for i in range(25):
            record_billable_usage(db, "t_bill", "csv_audit", 50, period_ym="2026-12", idempotency_key=f"bill-batch-{i}")

        stmt = generate_monthly_statement(db, "t_bill", period_ym="2026-12", plan_id="pro")
        assert stmt["total_metered_units"] == 10 + 25 * 50
        assert isinstance(stmt["total_cents"], int) and stmt["total_cents"] > 0
        pdf = export_invoice_pdf(stmt)
        assert pdf.startswith(b"%PDF-1.4") and len(pdf) > 400
    return {"total_metered_units": stmt["total_metered_units"], "total_cents": stmt["total_cents"], "pdf_verified": True}


def main() -> int:
    t0 = time.perf_counter()
    report = {
        "schema": "signalforge.enterprise_subsystems_chaos_certificate.v1",
        "nodejs_sdk_e2e": test_live_nodejs_sdk_e2e(),
        "keyring_rotation_chaos": test_keyring_rotation_and_revocation_chaos(),
        "outbox_dlq_chaos": test_outbox_dlq_replay_chaos(),
        "legal_hold_retention_mutation": test_legal_hold_and_retention_mutation(),
        "agent_guard_mutations": test_agent_guard_mutations(),
        "billing_ledger_idempotency": test_billing_ledger_precision_and_idempotency(),
    }
    report["elapsed_sec"] = round(time.perf_counter() - t0, 2)
    report["verdict"] = "ENTERPRISE_CHAOS_PASS"
    report["certificate_sha256"] = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    node_tag = "Node.js SDK E2E PASS" if report["nodejs_sdk_e2e"].get("node_e2e_passed") else "Node.js skipped"
    print(
        f"[PASS] 59th Suite: Enterprise Subsystems Chaos & Mutation ({node_tag}, KeyRing 3x Rotation/Revoke, "
        f"Outbox DLQ Replay, Legal Hold + Archive Tamper, Agent Guard PII/Budget, Integer-Cent Billing) "
        f"verified in {report['elapsed_sec']}s! Cert: {report['certificate_sha256'][:16]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
