"""signalforge.cli — Developer-Friendly CLI (init · dev · verify · export-sdk) for Plug-and-Play Regulated SaaS Apps."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any, Dict

from signalforge.adapters import run_deploy_preflight
from signalforge.agent_guard import AgentPolicyGuard
from signalforge.approvals import ApprovalGateStore
from signalforge.attestation import generate_master_attestation, verify_signed_zip
from signalforge.backup import create_verified_backup, restore_verified_backup
from signalforge.billing_ledger import generate_monthly_statement, mark_invoice_paid, record_billable_usage
from signalforge.compliance_pack import generate_compliance_pack
from signalforge.control_plane import evaluate_control_plane_readiness, export_readiness_pdf
from signalforge.core import TenantStore
from signalforge.federation import FederationLedger
from signalforge.flags import FeatureFlagStore
from signalforge.gtm import build_gtm_bundle
from signalforge.incidents import IncidentStore
from signalforge.keys import KeyRing
from signalforge.mcp import serve_mcp_stdio
from signalforge.onboarding import provision_enterprise_tenant
from signalforge.outbox import EventOutbox
from signalforge.packs import list_domain_packs
from signalforge.policy_engine import POLICY_PRESETS, evaluate_policy, list_policy_presets
from signalforge.registry import install_registry_pack, list_registry_packs
from signalforge.residency import DataResidencyRouter
from signalforge.retention import get_legal_hold, run_retention_sweep, set_legal_hold
from signalforge.rfp_responder import STANDARD_QUESTION_BANK, answer_security_questionnaire, build_rfp_binder_zip
from signalforge.roi_proposal import export_proposal_pdf, generate_enterprise_proposal
from signalforge.runtime import SaaSApp
from signalforge.sandbox import run_ephemeral_sandbox_scenario
from signalforge.sdk import SignalForgeClient
from signalforge.sentinel import run_sentinel_cycle
from signalforge.tprm import SubprocessorRegistry

SF_DIR = Path(__file__).resolve().parent


def _scaffold_app_py(slug: str, name: str, template: str) -> str:
    return f'''"""{name} — Production SaaS App Scaffolded with SignalForge Kit (`{template}` template)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Tuple

from signalforge import SaaSApp, TenantStore
from signalforge.delivery import deliver_signed_webhook
from signalforge.domain_engines import evaluate_domain_csv
from signalforge.wsgi import build_wsgi_app

APP_DIR = Path(__file__).resolve().parent

app = SaaSApp(
    slug="{slug}",
    name="{name}",
    version="1.0.0",
    charter_note="{name} runs deterministic in-silico {template} verification; formal domain review remains required.",
    ui_html_path=APP_DIR / "index.html",
)


@app.route("POST", "/api/audit/upload", summary="Upload CSV & Run Domain-Specific Fail-Closed Verification")
def upload_csv(body: Dict[str, Any], claims: Dict[str, Any], store: TenantStore) -> Tuple[int, Dict[str, Any]]:
    csv_text = str(body.get("csv_text") or "")
    if not csv_text.strip():
        return 400, {{"ok": False, "error": "provide_csv_text"}}
    tid = str(claims["tenant_id"])
    saved_pol = store.get_tenant_policy(tid)
    eff_thr = body.get("thresholds") if isinstance(body.get("thresholds"), dict) else (saved_pol["thresholds"] if saved_pol else None)
    result = evaluate_domain_csv("{slug}", "{template}", csv_text, thresholds=eff_thr)
    if result.get("error") == "empty_csv":
        return 400, {{"ok": False, "error": "empty_csv"}}
    passed = bool(result["passed"])
    rec = store.record_run(tid, str(claims["sub"]), "{slug}_csv_audit", {{"rows": result["row_count"], "policy_sha256": result.get("policy_sha256", "")}}, result, passed)
    alerts_triggered = []
    if not passed:
        for wh in store.list_webhooks(tid):
            if not wh.get("active", True):
                continue
            wid = str(wh["webhook_id"])
            ev_payload = {{"app": "{slug}", "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "findings": result.get("findings", [])[:5]}}
            signed = store.sign_webhook_test(tid, wid, "run.blocked", ev_payload)
            if signed:
                alert_entry = {{"webhook_id": wid, "event_type": "run.blocked", "signature_header": signed["signature_header"], "delivered": False}}
                if str(wh.get("url", "")).startswith("http://127.0.0.1") or os.environ.get("SF_AUTO_DELIVER_WEBHOOKS") == "1":
                    full_wh = store.get_webhook_with_secret(tid, wid)
                    if full_wh:
                        dlv = deliver_signed_webhook(full_wh["url"], full_wh["secret"], tid, "run.blocked", ev_payload, max_attempts=1, timeout=2.0)
                        store.record_webhook_delivery(tid, wid, "run.blocked", dlv["delivered"], dlv["status_code"], dlv["attempts"], dlv["error"])
                        alert_entry["delivered"] = bool(dlv["delivered"])
                        alert_entry["status_code"] = int(dlv["status_code"])
                alerts_triggered.append(alert_entry)
    return 200, {{
        "ok": True,
        "run_id": rec["run_id"],
        "receipt_sha256": rec["receipt_sha256"],
        "passed": passed,
        "failed_rows": result.get("failed_rows", 0),
        "findings": result.get("findings", []),
        "policy_sha256": result.get("policy_sha256", ""),
        "alerts_triggered": alerts_triggered,
        "analysis": result,
    }}


def create_wsgi_app():
    """Return PEP 3333 WSGI callable for Gunicorn (`gunicorn "app:create_wsgi_app()"`)."""
    data_dir = Path(os.environ.get("SIGNALFORGE_DATA_DIR", str(APP_DIR / ".data")))
    wsgi_fn, _shutdown = build_wsgi_app(app, data_dir=data_dir)
    return wsgi_fn


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8400"))
    srv = app.build_server(host="0.0.0.0", port=p)
    print(f"{name} live on http://127.0.0.1:{{p}}/ (Dev Console: /portal, Docs: /docs)")
    srv.serve_forever()
'''


def _scaffold_test_app_py(slug: str, name: str, template: str) -> str:
    return f'''"""Domain-Specific Production Verification Test for {name} (`{slug}`)."""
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

    pass_csv, fail_csv = get_domain_sample_csvs("{slug}", "{template}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = mod.app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            cli = SignalForgeClient(f"http://127.0.0.1:{{port}}")
            cli.register("qa@{slug}.io", "DomainPass!2026")
            r_ok = cli.call("POST", "/api/audit/upload", {{"csv_text": pass_csv}})
            assert r_ok["ok"] is True and r_ok["passed"] is True, f"Expected pass for {slug}: {{r_ok}}"
            r_fail = cli.call("POST", "/api/audit/upload", {{"csv_text": fail_csv}})
            assert r_fail["ok"] is True and r_fail["passed"] is False, f"Expected fail-closed stop for {slug}: {{r_fail}}"
            print(f"[PASS] {slug} domain test passed (pass={{r_ok['analysis']['domain']}}, fail-closed stop verified).")
        finally:
            srv.shutdown()
            srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _scaffold_index_html(slug: str, name: str, template: str) -> str:
    from .gtm import build_workbench_html

    return build_workbench_html(slug=slug, name=name, template=template)


def _scaffold_dockerfile(slug: str) -> str:
    return f"""FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8400
WORKDIR /app
COPY . /app
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8400
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \\
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8400/readyz', timeout=3)"
CMD ["python", "app.py"]
"""


def _scaffold_render_yaml(slug: str) -> str:
    return f"""services:
  - type: web
    name: {slug}
    runtime: docker
    plan: starter
    healthCheckPath: /healthz
    envVars:
      - key: PORT
        value: "8400"
      - key: JWT_SECRET
        generateValue: true
"""


def _scaffold_fly_toml(slug: str) -> str:
    return f"""app = "{slug}"
primary_region = "iad"

[build]
  dockerfile = "Dockerfile"

[http_service]
  internal_port = 8400
  force_https = true
  auto_stop_machines = "stop"
  auto_start_machines = true
  min_machines_running = 0

[[http_service.checks]]
  grace_period = "10s"
  interval = "30s"
  method = "GET"
  timeout = "5s"
  path = "/healthz"
"""


def _scaffold_railway_json(slug: str) -> str:
    return json.dumps(
        {
            "$schema": "https://railway.app/railway.schema.json",
            "build": {"builder": "DOCKERFILE", "dockerfilePath": "Dockerfile"},
            "deploy": {"healthcheckPath": "/healthz", "restartPolicyType": "ON_FAILURE", "restartPolicyMaxRetries": 5},
        },
        indent=2,
    ) + "\n"


def _scaffold_gate_workflow(slug: str, template: str) -> str:
    return f"""name: SignalForge Fail-Closed Gate ({slug})
on: [push, pull_request]
jobs:
  domain-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Run Domain Verification Suite
        run: python test_app.py
      - name: Run Fail-Closed CI/CD Gate (Sample Check)
        run: |
          python -c "from signalforge.domain_engines import get_domain_sample_csvs; open('sample_pass.csv','w',encoding='utf-8').write(get_domain_sample_csvs('{slug}','{template}')[0])"
          python -m signalforge gate --slug {slug} --template {template} --csv sample_pass.csv --junit gate_junit.xml --pdf gate_certificate.pdf
"""


def _load_saas_app(app_file: Path) -> SaaSApp:
    spec = importlib.util.spec_from_file_location("sf_target_app", str(app_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {app_file}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    app = getattr(mod, "app", None)
    if not isinstance(app, SaaSApp):
        raise RuntimeError(f"{app_file} does not export a top-level `app = SaaSApp(...)`")
    return app


def cmd_init(args: argparse.Namespace) -> int:
    slug = args.slug.strip().lower().replace("_", "-")
    name = args.name or slug.replace("-", " ").title()
    out_dir = Path(args.out).resolve() / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    gtm = build_gtm_bundle(slug=slug, name=name, template=args.template)
    (out_dir / "app.py").write_text(_scaffold_app_py(slug, name, args.template), encoding="utf-8")
    (out_dir / "index.html").write_text(_scaffold_index_html(slug, name, args.template), encoding="utf-8")
    (out_dir / "landing.html").write_text(gtm["landing.html"], encoding="utf-8")
    (out_dir / "deck.html").write_text(gtm["deck.html"], encoding="utf-8")
    (out_dir / "whitepaper.html").write_text(gtm["whitepaper.html"], encoding="utf-8")
    (out_dir / "test_app.py").write_text(_scaffold_test_app_py(slug, name, args.template), encoding="utf-8")
    (out_dir / "Dockerfile").write_text(_scaffold_dockerfile(slug), encoding="utf-8")
    (out_dir / "render.yaml").write_text(_scaffold_render_yaml(slug), encoding="utf-8")
    (out_dir / "fly.toml").write_text(_scaffold_fly_toml(slug), encoding="utf-8")
    (out_dir / "railway.json").write_text(_scaffold_railway_json(slug), encoding="utf-8")
    gh_wf = out_dir / ".github" / "workflows"
    gh_wf.mkdir(parents=True, exist_ok=True)
    (gh_wf / "signalforge-gate.yml").write_text(_scaffold_gate_workflow(slug, args.template), encoding="utf-8")
    print(json.dumps({"ok": True, "slug": slug, "name": name, "template": args.template, "dir": str(out_dir), "files": ["app.py", "test_app.py", "index.html", "landing.html", "deck.html", "whitepaper.html", "Dockerfile", "render.yaml", "fly.toml", "railway.json", ".github/workflows/signalforge-gate.yml"]}, indent=2))
    return 0


def cmd_worker(args: argparse.Namespace) -> int:
    from signalforge.outbox import EventOutbox

    db_path = Path(args.db).resolve()
    ob = EventOutbox(db_path)
    try:
        while True:
            res = ob.process_batch(limit=int(args.limit))
            print(json.dumps({"ok": True, "db": str(db_path), **res}, indent=2))
            if args.once:
                return 0
            time.sleep(max(0.5, float(args.interval)))
    finally:
        ob.close()


def cmd_migrate(args: argparse.Namespace) -> int:
    from signalforge.migrations import SchemaMigrator

    mig = SchemaMigrator(Path(args.db).resolve())
    try:
        if args.action == "status":
            print(json.dumps(mig.status(), indent=2))
        elif args.action == "upgrade":
            print(json.dumps(mig.upgrade(target=args.target), indent=2))
        elif args.action == "downgrade":
            print(json.dumps(mig.downgrade(target=0 if args.target is None else args.target), indent=2))
        return 0
    finally:
        mig.close()


def cmd_gate(args: argparse.Namespace) -> int:
    import hashlib
    from xml.sax.saxutils import escape as xml_esc
    from signalforge.domain_engines import evaluate_domain_csv
    from signalforge.evidence import build_branded_pdf

    csv_path = Path(args.csv).resolve()
    if not csv_path.is_file():
        print(json.dumps({"ok": False, "error": f"csv_not_found: {csv_path}"}))
        return 2
    csv_text = csv_path.read_text(encoding="utf-8")
    thr = None
    if getattr(args, "thresholds", ""):
        raw_t = str(args.thresholds).strip()
        thr = json.loads(Path(raw_t).read_text(encoding="utf-8")) if Path(raw_t).is_file() else json.loads(raw_t)
    rep = evaluate_domain_csv(args.slug, args.template, csv_text, thresholds=thr)
    passed = bool(rep.get("passed"))
    receipt_sha = hashlib.sha256(f"{args.slug}|{rep.get('policy_sha256', '')}|{passed}|{csv_text}".encode("utf-8")).hexdigest()
    verdict = "VERIFICATION_PASS" if passed else "VERIFICATION_HOLD"

    if getattr(args, "junit", ""):
        findings = rep.get("findings") or []
        fail_block = "" if passed else f'    <failure message="{xml_esc("; ".join(str(x) for x in findings[:5]))}" type="DomainGateBreach">{xml_esc(chr(10).join(str(x) for x in findings))}</failure>\n'
        junit_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<testsuite name="signalforge.gate.{xml_esc(args.slug)}" tests="1" failures="{0 if passed else 1}" errors="0">\n'
            f'  <testcase classname="{xml_esc(args.slug)}" name="domain_fail_closed_gate">\n'
            f'{fail_block}'
            '  </testcase>\n'
            '</testsuite>\n'
        )
        jp = Path(args.junit).resolve()
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(junit_xml, encoding="utf-8")

    if getattr(args, "pdf", ""):
        pdf_bytes = build_branded_pdf(
            title=f"{args.slug} — CI/CD Gate Certificate",
            subtitle=f"SignalForge Fail-Closed Gate · {rep.get('domain', args.template)}",
            verdict=verdict,
            receipt_sha256=receipt_sha,
            kpi_rows=[
                ("Slug", args.slug),
                ("Domain", str(rep.get("domain", args.template))),
                ("Rows Checked", str(rep.get("row_count", 0))),
                ("Failed Rows", str(rep.get("failed_rows", 0))),
                ("Policy SHA-256", str(rep.get("policy_sha256", ""))[:16] + "..."),
            ],
            findings=[str(f) for f in (rep.get("findings") or [])],
            charter_note="Deterministic CI/CD fail-closed verification gate; formal human specialist sign-off remains required.",
        )
        pp = Path(args.pdf).resolve()
        pp.parent.mkdir(parents=True, exist_ok=True)
        pp.write_bytes(pdf_bytes)

    out = {"ok": True, "slug": args.slug, "verdict": verdict, "passed": passed, "receipt_sha256": receipt_sha, **rep}
    print(json.dumps(out, indent=2))
    return 0 if passed else 2


def cmd_dev(args: argparse.Namespace) -> int:
    app = _load_saas_app(Path(args.app_file).resolve())
    srv = app.build_server(host=args.host, port=args.port)
    print(f"[SignalForge] {app.name} running on http://{args.host}:{args.port}/ (Portal: /portal, Docs: /docs)")
    srv.serve_forever()
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    app = _load_saas_app(Path(args.app_file).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            client = SignalForgeClient(f"http://127.0.0.1:{port}")
            hz = client.healthz()
            assert hz["status"] == "ok" and hz["product"] == app.slug

            # 1. PBKDF2 signup + login
            client.register("qa@verify.example.com", "VerifyPass!2026")
            client.login("qa@verify.example.com", "VerifyPass!2026")

            # 2. Mint API Key -> authenticate via X-API-Key
            k = client.create_api_key("Verify CI")
            raw_key = k["key"]["api_key"]
            kid = k["key"]["key_id"]
            client.use_api_key(raw_key)

            # 3. Upload pass & fail-closed CSV if /api/audit/upload is mounted
            if ("POST", "/api/audit/upload") in app._routes:
                ok_res = client.call("POST", "/api/audit/upload", {"csv_text": "id,status\n1,pass\n2,pass"})
                assert ok_res["passed"] is True and len(ok_res["receipt_sha256"]) == 64
                fail_res = client.call("POST", "/api/audit/upload", {"csv_text": "id,status\n1,fail\n2,fail"})
                assert fail_res["passed"] is False

                # Verify 21 CFR Part 11 receipt integrity
                hist = client.run_history()
                assert hist["count"] >= 2
                vfy = client.verify_run(hist["runs"][0]["run_id"])
                assert vfy["integrity_valid"] is True

                # Verify PDF 1.4 & SHA-256 ZIP export
                pdf = client.download_bytes("/api/export.pdf")
                assert pdf.startswith(b"%PDF-1.4") and pdf.endswith(b"%%EOF\n")
                zraw = client.download_bytes("/api/export.zip")
                zf = zipfile.ZipFile(io.BytesIO(zraw))
                manifest = json.loads(zf.read("MANIFEST_SHA256.json").decode("utf-8"))
                for fn in ("report.pdf", "audit_result.json", "EXECUTIVE_SUMMARY.md"):
                    assert manifest["files_sha256"][fn] == hashlib.sha256(zf.read(fn)).hexdigest()

            # 4. Outbound webhook + HMAC verification
            wh = client.create_webhook("https://hooks.verify.io/sf")
            wt = client.test_webhook(wh["webhook"]["webhook_id"])
            canonical = json.dumps(wt["payload"], sort_keys=True).encode("utf-8")
            exp_sig = "sha256=" + hmac.new(wh["webhook"]["signing_secret"].encode("utf-8"), canonical, hashlib.sha256).hexdigest()
            assert hmac.compare_digest(wt["signature_header"], exp_sig)

            # 5. Revoke API key -> must fail 401
            client.revoke_api_key(kid)
            revoked_blocked = False
            try:
                client.run_history()
            except RuntimeError as exc:
                revoked_blocked = "HTTP 401" in str(exc)
            assert revoked_blocked, "Revoked API key was not rejected!"

            print(json.dumps({"ok": True, "verdict": "SIGNALFORGE_APP_VERIFIED", "slug": app.slug, "checks": ["healthz", "pbkdf2_auth", "api_key_x_header", "upload_fail_closed", "receipt_sha256_verify", "pdf_1_4", "signed_zip_manifest", "hmac_webhook", "api_key_revocation"]}, indent=2))
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


def cmd_export_sdk(args: argparse.Namespace) -> int:
    app = _load_saas_app(Path(args.app_file).resolve())
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = app.build_openapi()
    (out / "openapi.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    shutil.copyfile(SF_DIR / "sdk.py", out / "client.py")
    shutil.copyfile(SF_DIR / "sdk.mjs", out / "client.mjs")
    shutil.copyfile(SF_DIR / "sdk.d.ts", out / "client.d.ts")
    print(json.dumps({"ok": True, "slug": app.slug, "openapi_paths": len(spec["paths"]), "out_dir": str(out), "files": ["openapi.json", "client.py", "client.mjs", "client.d.ts"]}, indent=2))
    return 0


def cmd_deploy(args: argparse.Namespace) -> int:
    res = run_deploy_preflight(Path(args.app_dir).resolve(), strict_env=bool(args.strict))
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


def cmd_mcp(args: argparse.Namespace) -> int:
    app_file = Path(args.app_file).resolve()
    app = _load_saas_app(app_file)
    store = TenantStore(app_file.parent / ".data" / f"{app.slug}.sqlite3")
    try:
        serve_mcp_stdio(app, store, tenant_id=args.tenant_id, actor=args.actor)
    finally:
        store.close()
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    print(json.dumps({"ok": True, "packs": list_domain_packs()}, indent=2))
    return 0


def cmd_compliance_export(args: argparse.Namespace) -> int:
    app = _load_saas_app(Path(args.app_file).resolve())
    res = generate_compliance_pack(app.name, app.slug, Path(args.out))
    print(json.dumps(res, indent=2))
    return 0


def cmd_backup(args: argparse.Namespace) -> int:
    res = create_verified_backup(Path(args.db_path), Path(args.out))
    print(json.dumps(res, indent=2))
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    res = restore_verified_backup(Path(args.backup_zip), Path(args.to))
    print(json.dumps(res, indent=2))
    return 0


def cmd_keys(args: argparse.Namespace) -> int:
    kr = KeyRing(Path(args.db_path))
    try:
        if args.action == "list":
            res = kr.public_jwks_metadata()
        elif args.action == "rotate":
            res = kr.rotate_key(purpose=args.purpose)
        elif args.action == "revoke":
            if not args.kid:
                raise SystemExit("--kid is required for revoke")
            res = kr.revoke_key(args.kid)
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        kr.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_retention(args: argparse.Namespace) -> int:
    if args.action == "hold":
        res = set_legal_hold(Path(args.db_path), args.tenant, enabled=(args.state == "enable"), reason=args.reason, actor=args.actor)
    elif args.action == "status":
        res = get_legal_hold(Path(args.db_path), args.tenant)
    elif args.action == "sweep":
        res = run_retention_sweep(Path(args.db_path), args.tenant, max_age_days=float(args.days), archive_dir=Path(args.archive_dir))
    else:
        raise SystemExit(f"unknown action: {args.action}")
    print(json.dumps(res, indent=2))
    return 0


def cmd_outbox(args: argparse.Namespace) -> int:
    ob = EventOutbox(Path(args.db_path))
    try:
        if args.action == "status":
            res = ob.metrics()
        elif args.action == "enqueue":
            payload = json.loads(args.payload)
            res = ob.enqueue(args.tenant, args.event_type, args.url, payload, idempotency_key=args.idempotency_key or None, max_attempts=int(args.max_attempts))
        elif args.action == "process":
            res = ob.process_batch(limit=int(args.limit))
        elif args.action == "replay":
            if not args.event_id:
                raise SystemExit("--event-id is required for replay")
            res = ob.replay_dead_letter(args.event_id)
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        ob.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_billing(args: argparse.Namespace) -> int:
    if args.action == "record":
        res = record_billable_usage(
            Path(args.db_path),
            args.tenant,
            args.metric,
            int(args.units),
            actor=args.actor,
            period_ym=args.period or None,
            idempotency_key=args.idempotency_key or None,
        )
    elif args.action == "statement":
        res = generate_monthly_statement(Path(args.db_path), args.tenant, period_ym=args.period or None, plan_id=args.plan)
    elif args.action == "mark-paid":
        if not args.invoice_id:
            raise SystemExit("--invoice-id is required for mark-paid")
        res = mark_invoice_paid(Path(args.db_path), args.invoice_id, args.payment_ref)
    else:
        raise SystemExit(f"unknown action: {args.action}")
    print(json.dumps(res, indent=2))
    return 0


def cmd_onboard(args: argparse.Namespace) -> int:
    res = provision_enterprise_tenant(
        Path(args.db_path),
        org_name=args.org,
        admin_email=args.email,
        plan_id=args.plan,
        webhook_url=args.webhook_url,
        enable_legal_hold=bool(args.legal_hold),
        out_zip=Path(args.out_zip) if args.out_zip else None,
    )
    print(json.dumps(res, indent=2))
    return 0


def cmd_flags(args: argparse.Namespace) -> int:
    ff = FeatureFlagStore(Path(args.db_path))
    try:
        if args.action == "list":
            res: Any = {"ok": True, "flags": ff.list_flags(), "audit_log": ff.audit_log(limit=20)}
        elif args.action == "set":
            allow = [x.strip() for x in args.allow.split(",") if x.strip()] if args.allow else []
            deny = [x.strip() for x in args.deny.split(",") if x.strip()] if args.deny else []
            res = ff.set_flag(
                args.flag_key,
                enabled=not bool(args.disabled),
                rollout_pct=int(args.rollout),
                allow_tenants=allow,
                deny_tenants=deny,
                kill_switch=False,
                actor=args.actor,
                reason=args.reason,
            )
        elif args.action == "kill":
            res = ff.trip_kill_switch(args.flag_key, actor=args.actor, reason=args.reason)
        elif args.action == "eval":
            res = ff.evaluate(args.flag_key, args.tenant) if args.flag_key else ff.evaluate_all(args.tenant)
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        ff.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_incidents(args: argparse.Namespace) -> int:
    inc = IncidentStore(Path(args.db_path))
    try:
        if args.action == "list":
            res: Any = inc.list_incidents()
        elif args.action == "open":
            res = inc.open_incident(args.title, severity=args.severity, service_slug=args.service, commander=args.actor, summary=args.message)
        elif args.action == "update":
            res = inc.append_timeline(args.incident_id, args.message, actor=args.actor, status=args.status or None)
        elif args.action == "capa":
            res = inc.add_capa(args.incident_id, owner=args.actor, action_text=args.message, due_date=args.due_date)
        elif args.action == "close-capa":
            res = inc.close_capa(args.capa_id)
        elif args.action == "export-pdf":
            pdf = inc.export_postmortem_pdf(args.incident_id)
            out_p = Path(args.out_pdf).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(pdf)
            res = {"ok": True, "incident_id": args.incident_id, "pdf_path": str(out_p), "bytes": len(pdf)}
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        inc.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_approvals(args: argparse.Namespace) -> int:
    ag = ApprovalGateStore(Path(args.db_path))
    try:
        if args.action == "list":
            res: Any = ag.list_requests()
        elif args.action == "request":
            res = ag.request_approval(
                args.tenant,
                args.action_type,
                args.target,
                args.actor,
                required_approvers=int(args.quorum),
                rationale=args.comment,
            )
        elif args.action == "vote":
            res = ag.cast_vote(args.request_id, args.actor, decision=args.decision, role=args.role, comment=args.comment)
        elif args.action == "verify":
            res = ag.verify_certificate(args.request_id)
        elif args.action == "export-pdf":
            pdf = ag.export_approval_pdf(args.request_id)
            out_p = Path(args.out_pdf).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(pdf)
            res = {"ok": True, "request_id": args.request_id, "pdf_path": str(out_p), "bytes": len(pdf)}
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        ag.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    report = evaluate_control_plane_readiness(Path(args.data_dir), audit_tenant=args.tenant)
    if args.out_pdf:
        pdf_bytes = export_readiness_pdf(report)
        out_p = Path(args.out_pdf).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(pdf_bytes)
        report["pdf_path"] = str(out_p)
    print(json.dumps(report, indent=2))
    return 0 if int(report["readiness_score_100"]) >= int(args.min_score) else 1


def cmd_agent_guard(args: argparse.Namespace) -> int:
    ag = AgentPolicyGuard(Path(args.db_path))
    try:
        if args.action == "summary":
            res: Any = ag.summary()
        elif args.action == "policy":
            allow = [x.strip() for x in args.allow_tools.split(",") if x.strip()] if args.allow_tools else ["*"]
            deny = [x.strip() for x in args.deny_tools.split(",") if x.strip()] if args.deny_tools else []
            res = ag.set_policy(
                args.agent_id,
                tenant_id=args.tenant,
                allowed_tools=allow,
                denied_tools=deny,
                max_calls_per_window=int(args.max_calls),
                max_cost_cents_per_window=int(args.max_cost_cents),
            )
        elif args.action == "check":
            res = ag.authorize_and_record(
                args.agent_id,
                args.tool,
                arguments=json.loads(args.args_json),
                estimated_cost_cents=int(args.cost_cents),
            )
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        ag.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_residency(args: argparse.Namespace) -> int:
    dr = DataResidencyRouter(Path(args.db_path))
    try:
        if args.action == "summary":
            res: Any = dr.summary()
        elif args.action == "assign":
            allowed = [x.strip() for x in args.allowed_regions.split(",") if x.strip()] if args.allowed_regions else []
            res = dr.assign_tenant_region(
                args.tenant,
                args.region,
                allowed_regions=allowed,
                cross_border_export_allowed=bool(args.allow_cross_border),
                framework=args.framework,
                actor=args.actor,
            )
        elif args.action == "validate":
            res = dr.validate_operation(args.tenant, args.region, operation=args.operation, actor=args.actor)
        elif args.action == "export-pdf":
            pdf = dr.export_sovereignty_certificate_pdf(args.tenant)
            out_p = Path(args.out_pdf).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(pdf)
            res = {"ok": True, "tenant_id": args.tenant, "pdf_path": str(out_p), "bytes": len(pdf)}
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        dr.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_attest(args: argparse.Namespace) -> int:
    if args.action == "verify-zip":
        res = verify_signed_zip(Path(args.target))
        print(json.dumps(res, indent=2))
        return 0 if res.get("verified") else 1
    if args.action == "snapshot":
        res = generate_master_attestation(Path(args.target), audit_tenant=args.tenant)
        print(json.dumps(res, indent=2))
        return 0
    raise SystemExit(f"unknown action: {args.action}")


def cmd_sentinel(args: argparse.Namespace) -> int:
    findings = [{"severity": "CRITICAL", "title": args.finding}] if args.finding else []
    res = run_sentinel_cycle(
        Path(args.data_dir),
        tenant_id=args.tenant,
        findings=findings,
        affected_flag_key=args.flag_key,
        webhook_url=args.webhook_url,
    )
    print(json.dumps(res, indent=2))
    return 0


def cmd_registry(args: argparse.Namespace) -> int:
    if args.action == "list":
        res = list_registry_packs()
    elif args.action == "install":
        res = install_registry_pack(args.pack_id, Path(args.out))
    else:
        raise SystemExit(f"unknown action: {args.action}")
    print(json.dumps(res, indent=2))
    return 0


def cmd_proposal(args: argparse.Namespace) -> int:
    fws = [x.strip() for x in args.frameworks.split(",") if x.strip()] if args.frameworks else None
    prop = generate_enterprise_proposal(
        args.org,
        industry=args.industry,
        engineers_saved=int(args.engineers),
        frameworks=fws,
        plan_id=args.plan,
    )
    if args.out_pdf:
        pdf_p = Path(args.out_pdf).resolve()
        pdf_p.parent.mkdir(parents=True, exist_ok=True)
        pdf_p.write_bytes(export_proposal_pdf(prop))
        prop["pdf_path"] = str(pdf_p)
    print(json.dumps(prop, indent=2))
    return 0


def cmd_federation(args: argparse.Namespace) -> int:
    fl = FederationLedger(Path(args.db_path))
    try:
        if args.action == "summary":
            res: Any = fl.summary()
        elif args.action == "register":
            scopes = [x.strip() for x in args.scopes.split(",") if x.strip()] if args.scopes else ["compliance_receipt"]
            res = fl.register_peer(args.peer_id, args.org, allowed_scopes=scopes)
        elif args.action == "revoke":
            res = fl.revoke_peer(args.peer_id)
        elif args.action == "issue":
            res = fl.issue_envelope(args.peer_id, args.org, args.scope, args.artifact_sha256, ttl_seconds=int(args.ttl))
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        fl.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_sandbox(args: argparse.Namespace) -> int:
    res = run_ephemeral_sandbox_scenario(org_name=args.org, region=args.region)
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


def cmd_policy(args: argparse.Namespace) -> int:
    if args.action == "presets":
        print(json.dumps(list_policy_presets(), indent=2))
        return 0
    if args.action == "eval":
        if args.policy_file:
            pol = json.loads(Path(args.policy_file).read_text(encoding="utf-8"))
        else:
            if args.preset not in POLICY_PRESETS:
                raise SystemExit(f"unknown preset: {args.preset}")
            pol = POLICY_PRESETS[args.preset]
        workload = json.loads(Path(args.input_file).read_text(encoding="utf-8")) if args.input_file else json.loads(args.input_json)
        res = evaluate_policy(pol, workload)
        print(json.dumps(res, indent=2))
        return 0 if res.get("allowed") else 1
    raise SystemExit(f"unknown action: {args.action}")


def cmd_tprm(args: argparse.Namespace) -> int:
    reg = SubprocessorRegistry(Path(args.db_path))
    try:
        if args.action == "list":
            res: Any = reg.list_vendors()
        elif args.action == "register":
            res = reg.register_vendor(
                args.vendor_id,
                args.name,
                category=args.category,
                region=args.region,
                dpa_signed=bool(args.dpa_signed),
                baa_signed=bool(args.baa_signed),
                soc2_status=args.soc2,
                risk_tier=args.risk_tier,
            )
        elif args.action == "suspend":
            res = reg.suspend_vendor(args.vendor_id, reason=args.reason)
        elif args.action == "audit":
            res = reg.audit_compliance(required_region=args.region, require_baa=bool(args.require_baa), require_dpa=True)
            print(json.dumps(res, indent=2))
            return 0 if res.get("passed") else 1
        elif args.action == "export-pdf":
            pdf = reg.export_schedule_pdf()
            out_p = Path(args.out_pdf).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(pdf)
            res = {"ok": True, "pdf_path": str(out_p), "bytes": len(pdf)}
        else:
            raise SystemExit(f"unknown action: {args.action}")
    finally:
        reg.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_rfp(args: argparse.Namespace) -> int:
    if args.action == "bank":
        print(json.dumps({"ok": True, "questions": STANDARD_QUESTION_BANK}, indent=2))
        return 0
    if args.action == "answer":
        qs = json.loads(args.questions_json) if args.questions_json else list(STANDARD_QUESTION_BANK)
        res = answer_security_questionnaire(qs, prospect_org=args.org)
        if args.out_zip:
            zp = Path(args.out_zip).resolve()
            zp.parent.mkdir(parents=True, exist_ok=True)
            zp.write_bytes(build_rfp_binder_zip(res))
            res["binder_zip"] = str(zp)
        print(json.dumps(res, indent=2))
        return 0
    raise SystemExit(f"unknown action: {args.action}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="signalforge", description="SignalForge Kit — Plug-and-Play Regulated SaaS CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold a production-ready Signal Desk SaaS app")
    p_init.add_argument("slug", help="App slug (e.g., finaudit-desk)")
    p_init.add_argument("--name", default="", help="Human-readable app name")
    p_init.add_argument("--template", default="compliance", choices=["compliance", "telemetry", "finance"])
    p_init.add_argument("--out", default=".", help="Parent directory for scaffolded app")
    p_init.set_defaults(func=cmd_init)

    p_dev = sub.add_parser("dev", help="Run a SignalForge app locally")
    p_dev.add_argument("app_file", help="Path to app.py")
    p_dev.add_argument("--host", default="127.0.0.1")
    p_dev.add_argument("--port", type=int, default=8400)
    p_dev.set_defaults(func=cmd_dev)

    p_vfy = sub.add_parser("verify", help="Run automated security, upload, PDF/ZIP & webhook verification on an app")
    p_vfy.add_argument("app_file", help="Path to app.py")
    p_vfy.set_defaults(func=cmd_verify)

    p_sdk = sub.add_parser("export-sdk", help="Export OpenAPI 3.1 + Python & ESM JS/TS SDKs for an app")
    p_sdk.add_argument("app_file", help="Path to app.py")
    p_sdk.add_argument("--out", required=True, help="Output directory")
    p_sdk.set_defaults(func=cmd_export_sdk)

    p_dep = sub.add_parser("deploy", help="Run cloud deployment preflight checks (Docker, Render, JWT, Stripe, Postgres RLS)")
    p_dep.add_argument("app_dir", help="Path to app directory")
    p_dep.add_argument("--check", action="store_true", help="Run preflight check")
    p_dep.add_argument("--strict", action="store_true", help="Require live JWT_SECRET & STRIPE_SECRET_KEY in environment")
    p_dep.set_defaults(func=cmd_deploy)

    p_mcp = sub.add_parser("mcp", help="Expose a SignalForge app as a stdio MCP JSON-RPC 2.0 server")
    p_mcp.add_argument("app_file", help="Path to app.py")
    p_mcp.add_argument("--tenant-id", default="mcp_local")
    p_mcp.add_argument("--actor", default="agent@signalforge.example.com")
    p_mcp.set_defaults(func=cmd_mcp)

    p_pack = sub.add_parser("pack", help="List available plug-and-play vertical Domain Packs")
    p_pack.add_argument("action", choices=["list"])
    p_pack.set_defaults(func=cmd_pack)

    p_comp = sub.add_parser("compliance-export", help="Generate a SHA-256 signed SOC 2 & 21 CFR Part 11 procurement pack")
    p_comp.add_argument("app_file", help="Path to app.py")
    p_comp.add_argument("--out", required=True, help="Output directory")
    p_comp.set_defaults(func=cmd_compliance_export)

    p_bak = sub.add_parser("backup", help="Create a hot SHA-256 verified SQLite WAL backup archive")
    p_bak.add_argument("db_path", help="Path to .sqlite3 database")
    p_bak.add_argument("--out", required=True, help="Output .zip path")
    p_bak.set_defaults(func=cmd_backup)

    p_rst = sub.add_parser("restore", help="Verify SHA-256 integrity & restore a backup archive")
    p_rst.add_argument("backup_zip", help="Path to backup .zip")
    p_rst.add_argument("--to", required=True, help="Target .sqlite3 path")
    p_rst.set_defaults(func=cmd_restore)

    p_keys = sub.add_parser("keys", help="Zero-downtime JWT & webhook signing key rotation ring")
    p_keys.add_argument("action", choices=["list", "rotate", "revoke"])
    p_keys.add_argument("db_path", help="Path to .sqlite3 database")
    p_keys.add_argument("--purpose", default="jwt", choices=["jwt", "webhook"])
    p_keys.add_argument("--kid", default="", help="Key ID for revoke")
    p_keys.set_defaults(func=cmd_keys)

    p_ret = sub.add_parser("retention", help="Cryptographic legal-hold & retention archive sweep")
    p_ret.add_argument("action", choices=["hold", "status", "sweep"])
    p_ret.add_argument("db_path", help="Path to .sqlite3 database")
    p_ret.add_argument("--tenant", required=True, help="Tenant ID")
    p_ret.add_argument("--state", default="enable", choices=["enable", "disable"])
    p_ret.add_argument("--reason", default="Regulatory audit hold")
    p_ret.add_argument("--actor", default="compliance_officer")
    p_ret.add_argument("--days", type=float, default=2555.0, help="Max age in days before cold archival")
    p_ret.add_argument("--archive-dir", default="./retention_archives")
    p_ret.set_defaults(func=cmd_retention)

    p_ob = sub.add_parser("outbox", help="Transactional event outbox & dead-letter queue (DLQ) replay")
    p_ob.add_argument("action", choices=["status", "enqueue", "process", "replay"])
    p_ob.add_argument("db_path", help="Path to .sqlite3 database")
    p_ob.add_argument("--tenant", default="default_tenant")
    p_ob.add_argument("--event-type", default="run.completed")
    p_ob.add_argument("--url", default="http://127.0.0.1:9999/webhook")
    p_ob.add_argument("--payload", default="{}")
    p_ob.add_argument("--idempotency-key", default="")
    p_ob.add_argument("--max-attempts", type=int, default=3)
    p_ob.add_argument("--limit", type=int, default=25)
    p_ob.add_argument("--event-id", default="")
    p_ob.set_defaults(func=cmd_outbox)

    p_bil = sub.add_parser("billing", help="Integer-cent usage metering, monthly overage statements & invoice reconciliation")
    p_bil.add_argument("action", choices=["record", "statement", "mark-paid"])
    p_bil.add_argument("db_path", help="Path to .sqlite3 database")
    p_bil.add_argument("--tenant", default="default_tenant")
    p_bil.add_argument("--metric", default="audit_run")
    p_bil.add_argument("--units", type=int, default=1)
    p_bil.add_argument("--actor", default="cli_billing")
    p_bil.add_argument("--period", default="", help="YYYY-MM period")
    p_bil.add_argument("--plan", default="pro", choices=["starter", "pro", "enterprise"])
    p_bil.add_argument("--idempotency-key", default="")
    p_bil.add_argument("--invoice-id", default="")
    p_bil.add_argument("--payment-ref", default="ach_settled")
    p_bil.set_defaults(func=cmd_billing)

    p_onb = sub.add_parser("onboard", help="1-command atomic enterprise tenant provisioning & welcome kit generator")
    p_onb.add_argument("db_path", help="Path to .sqlite3 database")
    p_onb.add_argument("--org", required=True, help="Organization name")
    p_onb.add_argument("--email", required=True, help="Admin email")
    p_onb.add_argument("--plan", default="enterprise", choices=["starter", "pro", "enterprise"])
    p_onb.add_argument("--webhook-url", default="")
    p_onb.add_argument("--legal-hold", action="store_true")
    p_onb.add_argument("--out-zip", default="", help="Optional path for signed welcome kit ZIP")
    p_onb.set_defaults(func=cmd_onboard)

    p_flg = sub.add_parser("flags", help="Deterministic feature flags, canary rollouts & emergency kill-switches")
    p_flg.add_argument("action", choices=["list", "set", "eval", "kill"])
    p_flg.add_argument("db_path", help="Path to .sqlite3 database")
    p_flg.add_argument("--flag-key", default="")
    p_flg.add_argument("--tenant", default="default_tenant")
    p_flg.add_argument("--rollout", type=int, default=100)
    p_flg.add_argument("--allow", default="", help="Comma-separated allowlist tenant IDs")
    p_flg.add_argument("--deny", default="", help="Comma-separated denylist tenant IDs")
    p_flg.add_argument("--disabled", action="store_true")
    p_flg.add_argument("--actor", default="cli_ops")
    p_flg.add_argument("--reason", default="cli_flag_update")
    p_flg.set_defaults(func=cmd_flags)

    p_inc = sub.add_parser("incidents", help="Incident command, CAPA tracking & PDF 1.4 postmortem dossiers")
    p_inc.add_argument("action", choices=["list", "open", "update", "capa", "close-capa", "export-pdf"])
    p_inc.add_argument("db_path", help="Path to .sqlite3 database")
    p_inc.add_argument("--incident-id", default="")
    p_inc.add_argument("--capa-id", default="")
    p_inc.add_argument("--title", default="Service Incident")
    p_inc.add_argument("--severity", default="SEV-2")
    p_inc.add_argument("--service", default="")
    p_inc.add_argument("--status", default="")
    p_inc.add_argument("--message", default="Update recorded")
    p_inc.add_argument("--actor", default="oncall_sre")
    p_inc.add_argument("--due-date", default="2026-12-31")
    p_inc.add_argument("--out-pdf", default="./postmortem.pdf")
    p_inc.set_defaults(func=cmd_incidents)

    p_apr = sub.add_parser("approvals", help="Four-eyes dual-control approval gates & SHA-256 change certificates")
    p_apr.add_argument("action", choices=["list", "request", "vote", "verify", "export-pdf"])
    p_apr.add_argument("db_path", help="Path to .sqlite3 database")
    p_apr.add_argument("--request-id", default="")
    p_apr.add_argument("--tenant", default="default_tenant")
    p_apr.add_argument("--action-type", default="release_legal_hold")
    p_apr.add_argument("--target", default="resource")
    p_apr.add_argument("--actor", default="ops_engineer")
    p_apr.add_argument("--role", default="qa_director")
    p_apr.add_argument("--decision", default="approve", choices=["approve", "reject"])
    p_apr.add_argument("--quorum", type=int, default=2)
    p_apr.add_argument("--comment", default="")
    p_apr.add_argument("--out-pdf", default="./approval_certificate.pdf")
    p_apr.set_defaults(func=cmd_approvals)

    p_doc = sub.add_parser("doctor", help="Run 8-pillar enterprise readiness diagnostic & optional executive PDF 1.4 export")
    p_doc.add_argument("data_dir", help="Path to deployment .data directory")
    p_doc.add_argument("--tenant", default="default_tenant")
    p_doc.add_argument("--min-score", type=int, default=80, help="Minimum passing score (0-100) for CI gate")
    p_doc.add_argument("--out-pdf", default="", help="Optional path for Executive Readiness PDF 1.4")
    p_doc.set_defaults(func=cmd_doctor)

    p_ag = sub.add_parser("agent-guard", help="AI Agent Governance Gateway: tool allowlists, budgets & PII scrubbing")
    p_ag.add_argument("action", choices=["summary", "policy", "check"])
    p_ag.add_argument("db_path", help="Path to .sqlite3 database")
    p_ag.add_argument("--agent-id", default="copilot_agent")
    p_ag.add_argument("--tenant", default="default_tenant")
    p_ag.add_argument("--allow-tools", default="*")
    p_ag.add_argument("--deny-tools", default="")
    p_ag.add_argument("--max-calls", type=int, default=100)
    p_ag.add_argument("--max-cost-cents", type=int, default=5000)
    p_ag.add_argument("--tool", default="status")
    p_ag.add_argument("--args-json", default="{}")
    p_ag.add_argument("--cost-cents", type=int, default=10)
    p_ag.set_defaults(func=cmd_agent_guard)

    p_res = sub.add_parser("residency", help="Fail-closed multi-region data sovereignty & residency router")
    p_res.add_argument("action", choices=["summary", "assign", "validate", "export-pdf"])
    p_res.add_argument("db_path", help="Path to .sqlite3 database")
    p_res.add_argument("--tenant", default="default_tenant")
    p_res.add_argument("--region", default="us-east-1")
    p_res.add_argument("--allowed-regions", default="")
    p_res.add_argument("--allow-cross-border", action="store_true")
    p_res.add_argument("--framework", default="HIPAA")
    p_res.add_argument("--operation", default="write")
    p_res.add_argument("--actor", default="cli_ciso")
    p_res.add_argument("--out-pdf", default="./residency_certificate.pdf")
    p_res.set_defaults(func=cmd_residency)

    p_att = sub.add_parser("attest", help="Universal cryptographic ZIP/manifest verifier & master platform attestation")
    p_att.add_argument("action", choices=["verify-zip", "snapshot"])
    p_att.add_argument("target", help="Path to .zip archive (verify-zip) or .data directory (snapshot)")
    p_att.add_argument("--tenant", default="default_tenant")
    p_att.set_defaults(func=cmd_attest)

    p_sen = sub.add_parser("sentinel", help="Run autonomous closed-loop regulatory sentinel cycle")
    p_sen.add_argument("action", choices=["run"])
    p_sen.add_argument("data_dir", help="Path to deployment .data directory")
    p_sen.add_argument("--tenant", default="default_tenant")
    p_sen.add_argument("--finding", default="", help="Optional critical finding title to trigger containment")
    p_sen.add_argument("--flag-key", default="", help="Optional feature flag key to kill-switch on containment")
    p_sen.add_argument("--webhook-url", default="", help="Optional webhook URL for outbox alert")
    p_sen.set_defaults(func=cmd_sentinel)

    p_reg = sub.add_parser("registry", help="List or install certified signed compliance packs")
    p_reg.add_argument("action", choices=["list", "install"])
    p_reg.add_argument("--pack-id", default="eu-ai-act")
    p_reg.add_argument("--out", default="./compliance_pack")
    p_reg.set_defaults(func=cmd_registry)

    p_prp = sub.add_parser("proposal", help="Generate modeled Enterprise ROI & branded PDF 1.4 business-case proposal")
    p_prp.add_argument("--org", required=True)
    p_prp.add_argument("--industry", default="Regulated MedTech & Healthcare")
    p_prp.add_argument("--engineers", type=int, default=3)
    p_prp.add_argument("--plan", default="enterprise", choices=["starter", "pro", "enterprise"])
    p_prp.add_argument("--frameworks", default="soc2-type2,hipaa-baa,21-cfr-part-11")
    p_prp.add_argument("--out-pdf", default="")
    p_prp.set_defaults(func=cmd_proposal)

    p_fed = sub.add_parser("federation", help="Zero-trust cross-org cryptographic evidence exchange")
    p_fed.add_argument("action", choices=["summary", "register", "revoke", "issue"])
    p_fed.add_argument("db_path", help="Path to .sqlite3 database")
    p_fed.add_argument("--peer-id", default="peer_1")
    p_fed.add_argument("--org", default="Partner Org")
    p_fed.add_argument("--scopes", default="compliance_receipt,sbom_attestation")
    p_fed.add_argument("--scope", default="compliance_receipt")
    p_fed.add_argument("--artifact-sha256", default="0" * 64)
    p_fed.add_argument("--ttl", type=int, default=3600)
    p_fed.set_defaults(func=cmd_federation)

    p_sbx = sub.add_parser("sandbox", help="Run a 1-command 7-stage ephemeral end-to-end enterprise scenario proof")
    p_sbx.add_argument("action", choices=["run"])
    p_sbx.add_argument("--org", default="Aurora MedTech EU")
    p_sbx.add_argument("--region", default="eu-central-1")
    p_sbx.set_defaults(func=cmd_sandbox)

    p_pol = sub.add_parser("policy", help="Deterministic Compliance Policy-as-Code evaluator (CI gate)")
    p_pol.add_argument("action", choices=["presets", "eval"])
    p_pol.add_argument("--preset", default="fda-524b-strict")
    p_pol.add_argument("--policy-file", default="")
    p_pol.add_argument("--input-file", default="")
    p_pol.add_argument("--input-json", default="{}")
    p_pol.set_defaults(func=cmd_policy)

    p_tp = sub.add_parser("tprm", help="Third-Party Risk Management (TPRM) & Subprocessor Registry")
    p_tp.add_argument("action", choices=["list", "register", "suspend", "audit", "export-pdf"])
    p_tp.add_argument("db_path", help="Path to .sqlite3 database")
    p_tp.add_argument("--vendor-id", default="vendor_1")
    p_tp.add_argument("--name", default="Cloud Subprocessor")
    p_tp.add_argument("--category", default="cloud_infra")
    p_tp.add_argument("--region", default="")
    p_tp.add_argument("--dpa-signed", action="store_true")
    p_tp.add_argument("--baa-signed", action="store_true")
    p_tp.add_argument("--require-baa", action="store_true")
    p_tp.add_argument("--soc2", default="certified")
    p_tp.add_argument("--risk-tier", default="LOW")
    p_tp.add_argument("--reason", default="Risk policy violation")
    p_tp.add_argument("--out-pdf", default="./subprocessor_schedule.pdf")
    p_tp.set_defaults(func=cmd_tprm)

    p_rfp = sub.add_parser("rfp", help="Enterprise Security Questionnaire (SIG/CAIQ) Auto-Responder & Signed Evidence Binder")
    p_rfp.add_argument("action", choices=["bank", "answer"])
    p_rfp.add_argument("--org", default="Enterprise Security Review")
    p_rfp.add_argument("--questions-json", default="")
    p_rfp.add_argument("--out-zip", default="")
    p_rfp.set_defaults(func=cmd_rfp)

    p_gate = sub.add_parser("gate", help="Fail-closed CI/CD domain verification gate (exit 0=PASS, 2=STOP) with JUnit XML & PDF 1.4")
    p_gate.add_argument("--slug", required=True, help="Startup slug (e.g. robosafe-gate, finaudit-desk)")
    p_gate.add_argument("--template", default="compliance", help="Vertical template (telemetry, finance, compliance)")
    p_gate.add_argument("--csv", required=True, help="Path to CSV telemetry/audit batch")
    p_gate.add_argument("--thresholds", default="", help="Optional JSON string or JSON file path of threshold overrides")
    p_gate.add_argument("--junit", default="", help="Optional path to write standard JUnit XML report")
    p_gate.add_argument("--pdf", default="", help="Optional path to write Branded PDF 1.4 certificate")
    p_gate.set_defaults(func=cmd_gate)

    p_wrk = sub.add_parser("worker", help="Run durable async webhook/outbox delivery worker (exponential backoff + DLQ)")
    p_wrk.add_argument("--db", required=True, help="Path to outbox .sqlite3 database")
    p_wrk.add_argument("--once", action="store_true", help="Process one batch and exit (ideal for cron/CI)")
    p_wrk.add_argument("--interval", type=float, default=5.0, help="Polling interval in seconds when running continuously")
    p_wrk.add_argument("--limit", type=int, default=25, help="Max events per batch")
    p_wrk.set_defaults(func=cmd_worker)

    p_mig = sub.add_parser("migrate", help="Reversible SQLite schema migrations (status | upgrade | downgrade)")
    p_mig.add_argument("action", choices=["status", "upgrade", "downgrade"])
    p_mig.add_argument("--db", required=True, help="Path to .sqlite3 database")
    p_mig.add_argument("--target", type=int, default=None, help="Optional target schema version")
    p_mig.set_defaults(func=cmd_migrate)

    ns = ap.parse_args(argv)
    return int(ns.func(ns))


if __name__ == "__main__":
    raise SystemExit(main())
