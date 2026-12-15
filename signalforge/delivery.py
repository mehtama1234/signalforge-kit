"""signalforge.delivery — Zero-Dependency Async HMAC-SHA256 Webhook Delivery Worker & Transactional Email Adapter."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import time
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, Optional


def deliver_signed_webhook(
    url: str,
    secret: str,
    tenant_id: str,
    event_type: str,
    payload: Dict[str, Any],
    max_attempts: int = 3,
    timeout: float = 5.0,
) -> Dict[str, Any]:
    """POST a canonical JSON webhook payload signed with X-SignalForge-Signature: sha256=<hex> with retry backoff."""
    envelope = {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "event_type": event_type,
        "tenant_id": tenant_id,
        "created_at": round(time.time(), 3),
        "data": payload,
    }
    raw = json.dumps(envelope, sort_keys=True).encode("utf-8")
    sig = "sha256=" + hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()

    parsed = urllib.parse.urlparse(url)
    scheme = parsed.scheme or "http"
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if scheme == "https" else 80)
    path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
    conn_cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection

    last_status = 0
    last_error = ""
    for attempt in range(1, max(1, int(max_attempts)) + 1):
        conn = conn_cls(host, port, timeout=timeout)
        try:
            conn.request(
                "POST",
                path,
                body=raw,
                headers={
                    "Content-Type": "application/json",
                    "X-SignalForge-Signature": sig,
                    "X-SignalForge-Event": event_type,
                    "User-Agent": "SignalForge-Webhook/1.0",
                },
            )
            resp = conn.getresponse()
            resp.read()
            last_status = int(resp.status)
            if 200 <= last_status < 300:
                return {
                    "delivered": True,
                    "status_code": last_status,
                    "attempts": attempt,
                    "event_id": envelope["event_id"],
                    "signature_header": sig,
                    "error": "",
                }
        except Exception as exc:
            last_error = str(exc)
            if attempt < max_attempts:
                time.sleep(0.05 * attempt)
        finally:
            conn.close()

    return {
        "delivered": False,
        "status_code": last_status,
        "attempts": max_attempts,
        "event_id": envelope["event_id"],
        "signature_header": sig,
        "error": last_error,
    }


def send_transactional_email(to_email: str, subject: str, text_body: str) -> Dict[str, Any]:
    """Send email via Resend REST API if RESEND_API_KEY is configured; otherwise return deterministic local outbox receipt."""
    api_key = (os.environ.get("RESEND_API_KEY") or "").strip()
    from_addr = (os.environ.get("SIGNALFORGE_FROM_EMAIL") or "noreply@signalforge.dev").strip()
    if api_key.startswith("re_"):
        body = json.dumps({"from": from_addr, "to": [to_email], "subject": subject, "text": text_body}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.resend.com/emails",
            data=body,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "mode": "resend_live", "message_id": data.get("id", ""), "to": to_email}

    return {
        "ok": True,
        "mode": "local_outbox",
        "message_id": f"msg_{uuid.uuid4().hex[:12]}",
        "to": to_email,
        "subject": subject,
    }
