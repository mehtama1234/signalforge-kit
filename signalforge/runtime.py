"""signalforge.runtime — Plug-and-Play Regulated SaaS App Builder, HTTP/OpenAPI/Metrics Runtime & Signal Desk Asset Server."""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from signalforge.adapters import create_stripe_checkout_session
from signalforge.approvals import ApprovalGateStore
from signalforge.core import SecurityGuard, SlidingWindowRateLimiter, TenantStore, build_security_headers, make_request_id, verify_stripe_webhook
from signalforge.delivery import deliver_signed_webhook, send_transactional_email
from signalforge.domain_engines import compute_policy_sha256, detect_domain, merge_thresholds
from signalforge.entitlements import check_entitlements, is_admin_role, resolve_effective_tier
from signalforge.evidence import build_branded_pdf, build_signed_dossier_zip
from signalforge.gtm import build_gtm_bundle
from signalforge.mcp import handle_mcp_jsonrpc
from signalforge.postgres_adapter import open_tenant_store
from signalforge.sso import verify_sso_assertion
from signalforge.studio import build_studio_app_zip

UI_DIR = Path(__file__).resolve().parent / "ui"
STUDIO_APP_DIR = Path(__file__).resolve().parents[1] / "docs" / "studio-app"
_STUDIO_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
}


def _inject_studio_link(raw_html: bytes, is_portal: bool = False) -> bytes:
    if not STUDIO_APP_DIR.is_dir() or b"/studio-app/" in raw_html:
        return raw_html
    if not is_portal and b'<a href="/portal">Dev Console</a>' in raw_html:
        return raw_html.replace(
            b'<a href="/portal">Dev Console</a>',
            b'<a href="/portal">Dev Console</a>\n      <a href="/studio-app/">Studio</a>',
            1,
        )
    if b'<a class="sf-btn" href="/metrics">Prometheus /metrics</a>' in raw_html:
        return raw_html.replace(
            b'<a class="sf-btn" href="/metrics">Prometheus /metrics</a>',
            b'<a class="sf-btn" href="/metrics">Prometheus /metrics</a>\n        <a class="sf-btn" href="/studio-app/">SignalForge Studio</a>',
            1,
        )
    return raw_html


class SaaSApp:
    """Declarative, zero-dependency regulated SaaS app builder with built-in auth, API keys, audit ledger, PDF/ZIP, webhooks, /metrics, /docs & /portal."""

    def __init__(
        self,
        slug: str,
        name: str,
        version: str = "1.0.0",
        charter_note: str = "Deterministic in-silico verification tool; formal domain sign-off remains required.",
        pricing_tiers: Optional[List[Dict[str, Any]]] = None,
        ui_html_path: Optional[Path] = None,
    ) -> None:
        self.slug = slug
        self.name = name
        self.version = version
        self.charter_note = charter_note
        self.pricing_tiers = pricing_tiers or [
            {"id": f"{slug}_pro", "name": "Pro", "price_usd_mo": 499, "seats": 10, "features": ["Unlimited Uploads", "PDF 1.4 & SHA-256 ZIP Dossiers", "API Keys & Webhooks"]},
            {"id": f"{slug}_enterprise", "name": "Enterprise", "price_usd_mo": 1999, "seats": 50, "features": ["PostgreSQL RLS", "21 CFR Part 11 Audit Trail", "Dedicated Support"]},
        ]
        self.ui_html_path = ui_html_path
        self._routes: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def route(self, method: str, path: str, summary: str = "") -> Callable:
        """Register an authenticated JSON or binary endpoint."""
        m = method.upper()

        def _dec(fn: Callable) -> Callable:
            self._routes[(m, path)] = {"handler": fn, "summary": summary or f"{m} {path}"}
            return fn

        return _dec

    def build_openapi(self, server_url: str = "http://127.0.0.1:8400") -> Dict[str, Any]:
        paths: Dict[str, Any] = {
            "/healthz": {"get": {"summary": f"{self.name} Health", "responses": {"200": {"description": "OK"}}}},
            "/readyz": {"get": {"summary": f"{self.name} Readiness (DB & Schema)", "responses": {"200": {"description": "Ready"}, "503": {"description": "Not Ready"}}}},
            "/metrics": {"get": {"summary": "Prometheus Metrics", "responses": {"200": {"description": "OK"}}}},
            "/api/pricing": {"get": {"summary": "Pricing Tiers", "responses": {"200": {"description": "OK"}}}},
            "/api/auth/register": {"post": {"summary": "Register User (PBKDF2-HMAC-SHA256)", "responses": {"201": {"description": "Created"}}}},
            "/api/auth/login": {"post": {"summary": "Login User & Issue HS256 JWT", "responses": {"200": {"description": "OK"}}}},
            "/api/auth/token": {"post": {"summary": "Issue Demo HS256 JWT", "responses": {"201": {"description": "Created"}}}},
            "/api/keys": {
                "post": {"summary": "Mint Scoped SHA-256 API Key", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"201": {"description": "Created"}}},
                "get": {"summary": "List Tenant API Keys", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}},
            },
            "/api/keys/{key_id}": {"delete": {"summary": "Revoke API Key", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "Revoked"}}}},
            "/api/runs/history": {"get": {"summary": "Tenant Audit Run History", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/api/runs/{run_id}/verify": {"get": {"summary": "Verify 21 CFR Part 11 SHA-256 Receipt", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/api/usage": {"get": {"summary": "Tenant Usage Summary", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/api/webhooks": {
                "post": {"summary": "Register Tenant Webhook", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"201": {"description": "Created"}}},
                "get": {"summary": "List Tenant Webhooks", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}},
            },
            "/api/webhooks/test": {"post": {"summary": "Emit Signed Webhook Test", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/api/export.pdf": {"get": {"summary": "Download Branded PDF 1.4 Report", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "application/pdf"}}}},
            "/api/export.zip": {"get": {"summary": "Download SHA-256 Signed ZIP Dossier", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "application/zip"}}}},
            "/api/policy/thresholds": {
                "get": {"summary": "Get Tenant Domain Threshold Policy", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Update Tenant Domain Threshold Policy", "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}], "responses": {"200": {"description": "OK"}}},
            },
        }
        for (m, p), meta in self._routes.items():
            paths.setdefault(p, {})[m.lower()] = {
                "summary": meta["summary"],
                "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}],
                "responses": {"200": {"description": "OK"}},
            }
        return {
            "openapi": "3.1.0",
            "info": {"title": f"{self.name} API", "version": self.version},
            "servers": [{"url": server_url}],
            "components": {
                "securitySchemes": {
                    "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
                    "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
                }
            },
            "paths": paths,
        }

    def build_server(self, host: str = "127.0.0.1", port: int = 8400, data_dir: Optional[Path] = None) -> ThreadingHTTPServer:
        base_dir = data_dir or (Path.cwd() / ".data" / self.slug)
        base_dir.mkdir(parents=True, exist_ok=True)
        opened = open_tenant_store(base_dir / f"{self.slug}.sqlite3")
        store = opened["store"]
        approvals = opened.get("approvals") or ApprovalGateStore(base_dir / f"{self.slug}_approvals.sqlite3")
        db_backend = str(opened.get("backend", "sqlite_wal"))
        guard = SecurityGuard(os.environ.get("JWT_SECRET", f"sf_dev_secret_{self.slug}_2026"))
        wh_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", f"whsec_{self.slug}_dev")
        auth_limiter = SlidingWindowRateLimiter(max_requests=int(os.environ.get("SF_AUTH_RATE_LIMIT", "25")), window_seconds=60)
        started_at = time.time()
        metrics_lock = threading.Lock()
        metrics = {"requests_total": 0, "errors_total": 0}
        app_ref = self

        class Handler(BaseHTTPRequestHandler):
            def _send(self, st: int, raw: bytes, ctype: str, req_id: str, extra: Optional[Dict[str, str]] = None) -> None:
                with metrics_lock:
                    metrics["requests_total"] += 1
                    if st >= 400:
                        metrics["errors_total"] += 1
                self.send_response(st)
                for k, v in build_security_headers(req_id).items():
                    self.send_header(k, v)
                if extra:
                    for k, v in extra.items():
                        self.send_header(k, v)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _json(self, st: int, data: Dict[str, Any], req_id: str) -> None:
                self._send(st, json.dumps(data, indent=2).encode("utf-8"), "application/json; charset=utf-8", req_id)

            def _resolve_claims(self) -> Optional[Dict[str, Any]]:
                ak = (self.headers.get("X-API-Key") or "").strip()
                if ak:
                    return store.verify_api_key(ak)
                auth = (self.headers.get("Authorization") or "").strip()
                if auth.lower().startswith("bearer "):
                    tok = auth[7:].strip()
                    if tok.startswith("sf_live_") or tok.startswith("nf_live_"):
                        return store.verify_api_key(tok)
                    return guard.verify_token(tok)
                return None

            def _dispatch(self, method: str) -> None:
                req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                path = urlparse(self.path).path
                raw_body = b""
                body: Dict[str, Any] = {}
                if method == "POST":
                    clen = int(self.headers.get("Content-Length", "0") or "0")
                    if clen > 10 * 1024 * 1024:
                        self._json(413, {"ok": False, "error": "payload_too_large_max_10mb"}, req_id)
                        return
                    if clen > 0:
                        raw_body = self.rfile.read(clen)
                        try:
                            body = json.loads(raw_body.decode("utf-8"))
                        except Exception:
                            self._json(400, {"ok": False, "error": "invalid_json"}, req_id)
                            return

                if method == "GET" and path in ("/", "/app"):
                    if app_ref.ui_html_path and app_ref.ui_html_path.is_file():
                        self._send(200, _inject_studio_link(app_ref.ui_html_path.read_bytes(), is_portal=False), "text/html; charset=utf-8", req_id)
                    else:
                        self._send(200, _inject_studio_link((UI_DIR / "portal.html").read_bytes(), is_portal=True), "text/html; charset=utf-8", req_id)
                    return

                if method == "GET" and path in ("/landing", "/deck", "/whitepaper"):
                    fname = {"/landing": "landing.html", "/deck": "deck.html", "/whitepaper": "whitepaper.html"}[path]
                    disk_file = (app_ref.ui_html_path.parent / fname) if app_ref.ui_html_path else None
                    if disk_file and disk_file.is_file():
                        self._send(200, disk_file.read_bytes(), "text/html; charset=utf-8", req_id)
                    else:
                        gtm = build_gtm_bundle(app_ref.slug, app_ref.name, charter_note=app_ref.charter_note)
                        self._send(200, gtm[fname].encode("utf-8"), "text/html; charset=utf-8", req_id)
                    return

                if method == "GET" and path == "/portal":
                    self._send(200, _inject_studio_link((UI_DIR / "portal.html").read_bytes(), is_portal=True), "text/html; charset=utf-8", req_id)
                    return

                if method == "GET" and path == "/studio-app":
                    self._send(302, b"", "text/plain; charset=utf-8", req_id, {"Location": "/studio-app/"})
                    return

                if method == "GET" and path.startswith("/studio-app/"):
                    studio_root = STUDIO_APP_DIR.resolve()
                    rel = path[len("/studio-app/"):].lstrip("/") or "index.html"
                    target = (studio_root / rel).resolve()
                    if not studio_root.is_dir() or not target.is_relative_to(studio_root) or not target.is_file():
                        self._json(404, {"ok": False, "error": "studio_asset_not_found", "path": path}, req_id)
                        return
                    ctype = _STUDIO_MIME_TYPES.get(target.suffix.lower(), "application/octet-stream")
                    self._send(200, target.read_bytes(), ctype, req_id)
                    return

                if method == "GET" and path == "/studio":
                    self._send(200, (UI_DIR / "studio.html").read_bytes(), "text/html; charset=utf-8", req_id)
                    return

                if method == "POST" and path == "/api/studio/generate-zip":
                    zbytes = build_studio_app_zip(
                        slug=str(body.get("slug", "custom-saas")),
                        name=str(body.get("name", "Custom SaaS")),
                        template=str(body.get("template", "compliance")),
                        pass_floor_pct=float(body.get("pass_floor_pct", 85.0)),
                        pro_usd=int(body.get("pro_usd", 499)),
                        ent_usd=int(body.get("ent_usd", 1999)),
                        charter_note=str(body.get("charter_note", "")),
                    )
                    fname = f"{str(body.get('slug', 'custom-saas')).strip().lower() or 'custom-saas'}.zip"
                    self._send(200, zbytes, "application/zip", req_id, {"Content-Disposition": f'attachment; filename="{fname}"'})
                    return

                if method == "GET" and path == "/ui/signal-desk.css":
                    self._send(200, (UI_DIR / "signal-desk.css").read_bytes(), "text/css; charset=utf-8", req_id)
                    return

                if method == "GET" and path == "/ui/signal-desk.js":
                    self._send(200, (UI_DIR / "signal-desk.js").read_bytes(), "application/javascript; charset=utf-8", req_id)
                    return

                if method == "GET" and path in ("/healthz", "/api/healthz"):
                    self._json(200, {"status": "ok", "product": app_ref.slug, "name": app_ref.name, "version": app_ref.version, "ts": round(time.time(), 3)}, req_id)
                    return

                if method == "GET" and path in ("/readyz", "/api/readyz"):
                    try:
                        if hasattr(store, "healthcheck"):
                            hc = store.healthcheck()
                            if int(hc.get("tables", 0)) < 8 or int(hc.get("rls_tables", 0)) < 8:
                                self._json(503, {"status": "not_ready", "db": "rls_not_configured", **hc}, req_id)
                                return
                            self._json(200, {"status": "ready", "db": "ok", "backend": hc["backend"], "tables": hc["tables"], "rls_tables": hc["rls_tables"], "product": app_ref.slug, "version": app_ref.version}, req_id)
                        else:
                            with store._lock:
                                cnt = int(store._conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0])
                            self._json(200, {"status": "ready", "db": "ok", "backend": db_backend, "tables": cnt, "product": app_ref.slug, "version": app_ref.version}, req_id)
                    except Exception as exc:
                        self._json(503, {"status": "not_ready", "db": "error", "backend": db_backend, "error": str(exc)}, req_id)
                    return

                if method == "GET" and path == "/metrics":
                    with metrics_lock:
                        rt, et = metrics["requests_total"], metrics["errors_total"]
                    up = round(max(0.0, time.time() - started_at), 2)
                    txt = (
                        f"# TYPE signalforge_uptime_seconds gauge\nsignalforge_uptime_seconds {up}\n"
                        f"# TYPE signalforge_http_requests_total counter\nsignalforge_http_requests_total {rt}\n"
                        f"# TYPE signalforge_http_errors_total counter\nsignalforge_http_errors_total {et}\n"
                    )
                    self._send(200, txt.encode("utf-8"), "text/plain; version=0.0.4; charset=utf-8", req_id)
                    return

                if method == "GET" and path == "/openapi.json":
                    self._json(200, app_ref.build_openapi(f"http://{host}:{port}"), req_id)
                    return

                if method == "GET" and path == "/docs":
                    html = (
                        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{app_ref.name} · OpenAPI 3.1</title>"
                        "<link rel='stylesheet' href='/ui/signal-desk.css'></head><body><main class='sf-wrap'>"
                        f"<div class='sf-eyebrow'>SignalForge OpenAPI 3.1 Explorer</div><h1>{app_ref.name}</h1>"
                        "<p><a class='sf-btn' href='/'>← App</a> <a class='sf-btn' href='/portal'>Developer Console</a> <a class='sf-btn' href='/openapi.json'>Raw JSON</a></p>"
                        "<div id='list'>Loading...</div></main><script>fetch('/openapi.json').then(r=>r.json()).then(s=>{"
                        "let h='';for(const[p,ops]of Object.entries(s.paths||{}))for(const[m,i]of Object.entries(ops))"
                        "h+=`<div class='sf-card' style='margin:8px 0;padding:10px 14px;font-family:var(--sf-mono);font-size:12.5px;'><span class='sf-pill sf-pill-accent'>${m.toUpperCase()}</span> <b>${p}</b> — ${i.summary||''}</div>`;"
                        "document.getElementById('list').innerHTML=h;});</script></body></html>"
                    )
                    self._send(200, html.encode("utf-8"), "text/html; charset=utf-8", req_id)
                    return

                if method == "GET" and path == "/api/pricing":
                    self._json(200, {"ok": True, "product": app_ref.slug, "tiers": app_ref.pricing_tiers}, req_id)
                    return

                if method == "POST" and path == "/api/auth/register":
                    try:
                        usr = store.register_user(str(body.get("email", "")), str(body.get("password", "")), body.get("tenant_id"), str(body.get("role", "founder")), str(body.get("tier", "pro")))
                        issued = guard.issue_token(usr["tenant_id"], usr["email"], usr["role"], usr["tier"])
                        self._json(201, {"ok": True, "user": usr, **issued}, req_id)
                    except ValueError as exc:
                        self._json(409 if str(exc) == "email_already_registered" else 400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "POST" and path == "/api/auth/login":
                    client_ip = str(self.client_address[0] if self.client_address else "unknown")
                    if not auth_limiter.allow(f"login:{client_ip}"):
                        self._send(429, json.dumps({"ok": False, "error": "rate_limit_exceeded"}).encode("utf-8"), "application/json; charset=utf-8", req_id, {"Retry-After": "60"})
                        return
                    usr = store.authenticate_user(str(body.get("email", "")), str(body.get("password", "")))
                    if not usr:
                        self._json(401, {"ok": False, "error": "invalid_credentials"}, req_id)
                        return
                    issued = guard.issue_token(usr["tenant_id"], usr["email"], usr["role"], usr["tier"])
                    self._json(200, {"ok": True, "user": usr, **issued}, req_id)
                    return

                if method == "POST" and path == "/api/auth/request-reset":
                    tok_info = store.create_password_reset_token(str(body.get("email", "")))
                    if tok_info is None:
                        self._json(200, {"ok": True, "sent": True}, req_id)
                        return
                    mail = send_transactional_email(
                        tok_info["email"],
                        f"{app_ref.name} Password Reset",
                        f"Use this single-use reset token within 15 minutes: {tok_info['reset_token']}",
                    )
                    resp_payload: Dict[str, Any] = {"ok": True, "sent": True, "delivery": mail}
                    if mail.get("mode") == "local_outbox":
                        resp_payload["reset_token"] = tok_info["reset_token"]
                    self._json(200, resp_payload, req_id)
                    return

                if method == "POST" and path == "/api/auth/reset-password":
                    try:
                        changed = store.reset_password_with_token(str(body.get("reset_token", "")), str(body.get("new_password", "")))
                        if not changed:
                            self._json(400, {"ok": False, "error": "invalid_or_expired_reset_token"}, req_id)
                            return
                        self._json(200, {"ok": True, "password_reset": True}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "POST" and path == "/api/org/invites/accept":
                    try:
                        usr = store.accept_org_invite(str(body.get("invite_token", "")), str(body.get("password", "")))
                        if usr is None:
                            self._json(400, {"ok": False, "error": "invalid_or_expired_invite"}, req_id)
                            return
                        issued = guard.issue_token(usr["tenant_id"], usr["email"], usr["role"], usr["tier"])
                        self._json(201, {"ok": True, "user": usr, **issued}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "POST" and path == "/api/auth/sso/exchange":
                    assertion = str(body.get("assertion", "")).strip()
                    sso_claims = verify_sso_assertion(assertion)
                    if not sso_claims:
                        self._json(401, {"ok": False, "error": "invalid_sso_assertion"}, req_id)
                        return
                    usr = store.provision_sso_user(str(sso_claims["email"]), str(sso_claims["tenant_id"]), str(sso_claims.get("role", "clinician")), "enterprise")
                    issued = guard.issue_token(usr["tenant_id"], usr["email"], usr["role"], usr["tier"])
                    self._json(200, {"ok": True, "sso_issuer": sso_claims.get("iss", ""), "user": usr, **issued}, req_id)
                    return

                if method == "POST" and path == "/api/auth/token":
                    req_tid = str(body.get("tenant_id") or f"{app_ref.slug}_demo").strip()
                    allowed_demo_tenants = {
                        f"{app_ref.slug}_demo",
                        f"{app_ref.slug}_studio",
                        "portal_live",
                        "robosafe-gate_studio",
                        "finaudit-desk_studio",
                        "iot-telemetry-qc_studio",
                        "medreg-check_studio",
                        "biotrial-vault_studio",
                    }
                    if req_tid not in allowed_demo_tenants and os.environ.get("SF_ALLOW_UNSAFE_DEV_TOKENS") != "1":
                        caller_claims = self._resolve_claims()
                        if (
                            not caller_claims
                            or str(caller_claims.get("tenant_id", "")) != req_tid
                            or not is_admin_role(str(caller_claims.get("role", "")))
                        ):
                            self._json(
                                403,
                                {
                                    "ok": False,
                                    "error": "forbidden",
                                    "detail": "Unauthenticated token minting is restricted to demo tenants",
                                },
                                req_id,
                            )
                            return
                    try:
                        issued = guard.issue_token(req_tid, str(body.get("actor", f"founder@{app_ref.slug}.io")), str(body.get("role", "founder")), str(body.get("tier", "pro")))
                        self._json(201, {"ok": True, **issued}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "POST" and path == "/api/billing/checkout":
                    plan_id = str(body.get("plan_id", app_ref.pricing_tiers[0]["id"]))
                    email = str(body.get("email", f"buyer@{app_ref.slug}.io"))
                    tier = next((t for t in app_ref.pricing_tiers if t["id"] == plan_id), app_ref.pricing_tiers[0])
                    session = create_stripe_checkout_session(app_ref.slug, plan_id, email, int(tier.get("price_usd_mo", 499)) * 100)
                    self._json(201, session, req_id)
                    return

                if method == "POST" and path == "/api/billing/webhook":
                    if not verify_stripe_webhook(raw_body, self.headers.get("X-Stripe-Signature", ""), wh_secret):
                        self._json(400, {"ok": False, "error": "invalid_webhook_signature"}, req_id)
                        return
                    ev_type = str(body.get("type", "checkout.session.completed"))
                    ev_obj = (body.get("data") or {}).get("object") or {}
                    sub_tid = str(ev_obj.get("tenant_id") or body.get("tenant_id") or "")
                    sub_rec = None
                    if sub_tid:
                        st_val = "canceled" if "deleted" in ev_type else ("past_due" if "failed" in ev_type else "active")
                        sub_rec = store.upsert_subscription(sub_tid, str(ev_obj.get("plan_id") or body.get("plan_id") or "pro"), st_val, str(ev_obj.get("customer_email") or ""), str(ev_obj.get("id") or ""))
                    self._json(200, {"ok": True, "received": True, "event_type": ev_type, "subscription": sub_rec}, req_id)
                    return

                claims = self._resolve_claims()
                if not claims:
                    self._json(401, {"ok": False, "error": "unauthorized"}, req_id)
                    return

                tid, actor = str(claims["tenant_id"]), str(claims["sub"])
                actor_role = str(claims.get("role", "founder"))
                eff_tier = resolve_effective_tier(store.get_subscription(tid), str(claims.get("tier", "free")))
                active_keys_n = sum(1 for k in store.list_api_keys(tid) if not k["revoked"])
                active_wh_n = len(store.list_webhooks(tid))
                total_runs_n = len(store.list_runs(tid, limit=5000))
                ent = check_entitlements(eff_tier, active_keys_n, active_wh_n, total_runs_n)

                if method == "GET" and path == "/api/org/members":
                    self._json(200, {"ok": True, "tenant_id": tid, "members": store.list_org_members(tid)}, req_id)
                    return
                if method == "GET" and path == "/api/org/entitlements":
                    self._json(200, {"ok": True, "tenant_id": tid, "entitlements": ent}, req_id)
                    return
                if method == "POST" and path == "/api/org/invites":
                    if not is_admin_role(actor_role):
                        self._json(403, {"ok": False, "error": "forbidden_admin_role_required"}, req_id)
                        return
                    try:
                        inv = store.create_org_invite(tid, actor, str(body.get("email", "")), str(body.get("role", "viewer")))
                        self._json(201, {"ok": True, "invite": inv}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return
                if method == "GET" and path == "/api/usage":
                    self._json(200, {"ok": True, "usage": store.usage_summary(tid)}, req_id)
                    return
                if method == "GET" and path == "/api/billing/subscription":
                    self._json(200, {"ok": True, "subscription": store.get_subscription(tid)}, req_id)
                    return
                if method == "DELETE" and path == "/api/tenant/purge":
                    if not is_admin_role(actor_role):
                        self._json(403, {"ok": False, "error": "forbidden_admin_role_required"}, req_id)
                        return
                    self._json(200, {"ok": True, **store.purge_tenant_data(tid)}, req_id)
                    return
                if method == "POST" and path == "/api/keys":
                    if not is_admin_role(actor_role):
                        self._json(403, {"ok": False, "error": "forbidden_admin_role_required"}, req_id)
                        return
                    if not ent["can_create_api_key"]:
                        self._json(402, {"ok": False, "error": "plan_api_key_quota_exceeded", "entitlements": ent}, req_id)
                        return
                    self._json(201, {"ok": True, "key": store.create_api_key(tid, actor, str(body.get("label", "API Key")), actor_role, eff_tier)}, req_id)
                    return
                if method == "GET" and path == "/api/keys":
                    self._json(200, {"ok": True, "keys": store.list_api_keys(tid)}, req_id)
                    return
                if method == "DELETE" and path.startswith("/api/keys/"):
                    if not is_admin_role(actor_role):
                        self._json(403, {"ok": False, "error": "forbidden_admin_role_required"}, req_id)
                        return
                    kid = path[len("/api/keys/"):].strip("/")
                    if not store.revoke_api_key(tid, kid):
                        self._json(404, {"ok": False, "error": "api_key_not_found"}, req_id)
                        return
                    self._json(200, {"ok": True, "key_id": kid, "revoked": True}, req_id)
                    return
                if method == "GET" and path == "/api/runs/history":
                    runs = store.list_runs(tid)
                    self._json(200, {"ok": True, "tenant_id": tid, "count": len(runs), "runs": runs}, req_id)
                    return
                if method == "GET" and path == "/api/runs/verify-chain":
                    chain = store.verify_audit_chain(tid)
                    self._json(200, {"ok": True, **chain}, req_id)
                    return
                if method == "GET" and path.startswith("/api/runs/") and path.endswith("/verify"):
                    rid = path[len("/api/runs/"):-len("/verify")].strip("/")
                    v = store.verify_run_receipt(tid, rid)
                    if not v:
                        self._json(404, {"ok": False, "error": "run_not_found"}, req_id)
                        return
                    self._json(200, {"ok": True, **v}, req_id)
                    return
                if method == "POST" and path == "/api/webhooks":
                    try:
                        self._json(201, {"ok": True, "webhook": store.create_webhook(tid, str(body.get("url", "")), body.get("events"), body.get("secret"))}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return
                if method == "GET" and path == "/api/webhooks":
                    self._json(200, {"ok": True, "webhooks": store.list_webhooks(tid)}, req_id)
                    return
                if method == "POST" and path == "/api/webhooks/test":
                    signed = store.sign_webhook_test(tid, str(body.get("webhook_id", "")), str(body.get("event_type", "run.completed")), body.get("payload"))
                    if not signed:
                        self._json(404, {"ok": False, "error": "webhook_not_found"}, req_id)
                        return
                    self._json(200, {"ok": True, **signed}, req_id)
                    return
                if method == "POST" and path == "/api/webhooks/deliver":
                    wid = str(body.get("webhook_id", ""))
                    wh = store.get_webhook_with_secret(tid, wid)
                    if not wh:
                        self._json(404, {"ok": False, "error": "webhook_not_found"}, req_id)
                        return
                    ev_type = str(body.get("event_type", "run.completed"))
                    res = deliver_signed_webhook(wh["url"], wh["secret"], tid, ev_type, body.get("payload") or {"status": "ok"})
                    rec = store.record_webhook_delivery(tid, wid, ev_type, res["delivered"], res["status_code"], res["attempts"], res["error"])
                    self._json(200, {"ok": res["delivered"], "delivery": rec, "signature_header": res["signature_header"]}, req_id)
                    return
                if method == "GET" and path == "/api/webhooks/deliveries":
                    self._json(200, {"ok": True, "deliveries": store.list_webhook_deliveries(tid)}, req_id)
                    return

                if method == "GET" and path in ("/api/export.pdf", "/api/export.zip"):
                    run = store.latest_run(tid)
                    if not run:
                        self._json(404, {"ok": False, "error": "no_runs_to_export"}, req_id)
                        return
                    verdict = "VERIFICATION_PASS" if run["passed"] else "VERIFICATION_HOLD"
                    kpis = [
                        ("Application", app_ref.name),
                        ("Workflow", run["workflow"]),
                        ("Tenant / Actor", f"{run['tenant_id']} / {run['actor']}"),
                        ("Run ID", run["run_id"]),
                    ]
                    for k, v in list(run["result"].items())[:6]:
                        if isinstance(v, (str, int, float, bool)):
                            kpis.append((str(k), str(v)))
                    findings = [str(f) for f in (run["result"].get("findings") or [f"Workflow `{run['workflow']}` completed with verdict {verdict}."])]
                    pdf = build_branded_pdf(
                        title=f"{app_ref.name} — Signed Verification Report",
                        subtitle=f"SignalForge Evidence Engine · {run['workflow']}",
                        verdict=verdict,
                        receipt_sha256=run["receipt_sha256"],
                        kpi_rows=kpis,
                        findings=findings,
                        charter_note=app_ref.charter_note,
                    )
                    if path.endswith(".pdf"):
                        self._send(200, pdf, "application/pdf", req_id, {"Content-Disposition": f'attachment; filename="{app_ref.slug}_report.pdf"'})
                    else:
                        zbytes = build_signed_dossier_zip(app_ref.slug, f"{app_ref.name} Dossier", verdict, run["receipt_sha256"], run["result"], pdf, app_ref.charter_note)
                        self._send(200, zbytes, "application/zip", req_id, {"Content-Disposition": f'attachment; filename="{app_ref.slug}_dossier.zip"'})
                    return

                if method == "GET" and path == "/api/policy/thresholds":
                    dom = detect_domain(app_ref.slug, "")
                    saved = store.get_tenant_policy(tid)
                    eff = merge_thresholds(dom, saved["thresholds"] if saved else None)
                    psha = compute_policy_sha256({"domain": dom, **eff})
                    self._json(200, {"ok": True, "domain": dom, "tenant_id": tid, "thresholds": eff, "policy_sha256": psha, "customized": saved is not None}, req_id)
                    return
                if method == "POST" and path == "/api/policy/thresholds":
                    dom = detect_domain(app_ref.slug, "")
                    raw_ov = body.get("thresholds") if isinstance(body.get("thresholds"), dict) else body
                    eff = merge_thresholds(dom, raw_ov)
                    rec = store.set_tenant_policy(tid, eff, updated_by=actor)
                    psha = compute_policy_sha256({"domain": dom, **eff})
                    self._json(200, {"ok": True, "domain": dom, "tenant_id": tid, "thresholds": eff, "policy_sha256": psha, "updated_by": actor, "updated_at": rec["updated_at"]}, req_id)
                    return

                if method == "POST" and path == "/api/approvals/request":
                    try:
                        req_rec = approvals.request_approval(
                            tenant_id=tid,
                            action_type=str(body.get("action_type") or "release_signoff"),
                            target_resource=str(body.get("target_resource") or app_ref.slug),
                            requester=str(body.get("requester") or actor),
                            payload=body.get("payload") if isinstance(body.get("payload"), dict) else {},
                            required_approvers=int(body.get("required_approvers") or 2),
                            rationale=str(body.get("rationale") or ""),
                        )
                        self._json(201, {"ok": True, "request": req_rec}, req_id)
                    except ValueError as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "GET" and path == "/api/approvals":
                    self._json(200, approvals.list_requests(tenant_id=tid), req_id)
                    return

                if method == "POST" and path == "/api/approvals/vote":
                    try:
                        updated = approvals.cast_vote(
                            request_id=str(body.get("request_id") or ""),
                            approver=str(body.get("approver") or actor),
                            decision=str(body.get("decision") or "approve"),
                            role=str(body.get("role") or "reviewer"),
                            comment=str(body.get("comment") or ""),
                            tenant_id=tid,
                        )
                        self._json(200, {"ok": True, "request": updated}, req_id)
                    except PermissionError as exc:
                        self._json(403, {"ok": False, "error": str(exc)}, req_id)
                    except (ValueError, KeyError) as exc:
                        self._json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

                if method == "GET" and path.startswith("/api/approvals/") and path.endswith("/verify"):
                    req_id_param = path[len("/api/approvals/") : -len("/verify")].strip("/")
                    try:
                        ver = approvals.verify_certificate(req_id_param, tenant_id=tid)
                        self._json(200, ver, req_id)
                    except KeyError:
                        self._json(404, {"ok": False, "error": "approval_request_not_found"}, req_id)
                    return

                if method == "GET" and path.startswith("/api/approvals/") and path.endswith("/certificate.pdf"):
                    req_id_param = path[len("/api/approvals/") : -len("/certificate.pdf")].strip("/")
                    try:
                        req_rec = approvals.get_request(req_id_param, tenant_id=tid)
                    except KeyError:
                        self._json(404, {"ok": False, "error": "approval_request_not_found"}, req_id)
                        return
                    pdf = approvals.export_approval_pdf(req_id_param, issuer_name=app_ref.name, tenant_id=tid)
                    self._send(200, pdf, "application/pdf", req_id, {"Content-Disposition": f'attachment; filename="{app_ref.slug}_approval_certificate.pdf"'})
                    return

                if method == "POST" and path == "/mcp":
                    st, rpc_resp = handle_mcp_jsonrpc(app_ref, body, claims, store)
                    self._json(st, rpc_resp, req_id)
                    return

                spec = app_ref._routes.get((method, path))
                if spec is not None:
                    st, data = spec["handler"](body, claims, store)
                    if isinstance(data, dict) and "_binary" in data:
                        self._send(st, data["_binary"], str(data.get("_content_type", "application/octet-stream")), req_id, {"Content-Disposition": f'attachment; filename="{data.get("_filename", "export.bin")}"'})
                    else:
                        self._json(st, data, req_id)
                    return

                self._json(404, {"ok": False, "error": "not_found", "path": path}, req_id)

            def do_OPTIONS(self) -> None:
                req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                self.send_response(204)
                for k, v in build_security_headers(req_id).items():
                    self.send_header(k, v)
                self.end_headers()

            def do_GET(self) -> None:
                self._dispatch("GET")

            def do_POST(self) -> None:
                self._dispatch("POST")

            def do_DELETE(self) -> None:
                self._dispatch("DELETE")

            def log_message(self, format: str, *args: Any) -> None:
                return

        class _Server(ThreadingHTTPServer):
            request_queue_size = 64
            daemon_threads = True

        srv = _Server((host, port), Handler)
        _orig_close = srv.server_close

        def _close() -> None:
            store.close()
            approvals.close()
            _orig_close()

        srv.server_close = _close  # type: ignore[method-assign]
        return srv
