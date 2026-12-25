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


import threading

RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


class CircuitBreaker:
    """Thread-safe wire-level circuit breaker (closed -> open -> half_open -> closed)."""

    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 0.5) -> None:
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout = max(0.05, float(recovery_timeout))
        self._lock = threading.Lock()
        self._failures = 0
        self._state = "closed"
        self._opened_at = 0.0

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "open" and (time.time() - self._opened_at) >= self.recovery_timeout:
                self._state = "half_open"
            return self._state

    def allow_request(self) -> bool:
        return self.state in ("closed", "half_open")

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._state = "closed"

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._state = "open"
                self._opened_at = time.time()


def deliver_signed_webhook(
    url: str,
    secret: str,
    tenant_id: str,
    event_type: str,
    payload: Dict[str, Any],
    max_attempts: int = 3,
    timeout: float = 5.0,
    circuit_breaker: Optional[CircuitBreaker] = None,
) -> Dict[str, Any]:
    """POST a canonical JSON webhook payload signed with X-SignalForge-Signature: sha256=<hex> with 429/503 backoff & circuit breaker."""
    envelope = {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "event_type": event_type,
        "tenant_id": tenant_id,
        "created_at": round(time.time(), 3),
        "data": payload,
    }
    raw = json.dumps(envelope, sort_keys=True).encode("utf-8")
    sig = "sha256=" + hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()

    if circuit_breaker is not None and not circuit_breaker.allow_request():
        return {
            "delivered": False,
            "status_code": 0,
            "attempts": 0,
            "event_id": envelope["event_id"],
            "signature_header": sig,
            "error": "circuit_breaker_open",
        }

    parsed = urllib.parse.urlparse(url)
    scheme = parsed.scheme or "http"
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if scheme == "https" else 80)
    path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
    conn_cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection

    last_status = 0
    last_error = ""
    attempts_made = 0
    for attempt in range(1, max(1, int(max_attempts)) + 1):
        attempts_made = attempt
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
            retry_after = resp.getheader("Retry-After")
            resp.read()
            last_status = int(resp.status)
            if 200 <= last_status < 300:
                if circuit_breaker is not None:
                    circuit_breaker.record_success()
                return {
                    "delivered": True,
                    "status_code": last_status,
                    "attempts": attempt,
                    "event_id": envelope["event_id"],
                    "signature_header": sig,
                    "error": "",
                }
            last_error = f"http_{last_status}"
            if last_status not in RETRYABLE_STATUSES:
                break
            if attempt < max_attempts:
                delay = 0.05 * attempt
                if retry_after:
                    try:
                        delay = min(1.0, max(0.01, float(retry_after)))
                    except Exception:
                        pass
                time.sleep(delay)
        except Exception as exc:
            last_error = str(exc)
            if attempt < max_attempts:
                time.sleep(0.05 * attempt)
        finally:
            conn.close()

    if circuit_breaker is not None:
        circuit_breaker.record_failure()
    return {
        "delivered": False,
        "status_code": last_status,
        "attempts": attempts_made,
        "event_id": envelope["event_id"],
        "signature_header": sig,
        "error": last_error,
    }


def send_transactional_email(to_email: str, subject: str, text_body: str) -> Dict[str, Any]:
    """Send email via Resend REST API if RESEND_API_KEY is configured; otherwise return deterministic local outbox receipt."""
    api_key = (os.environ.get("RESEND_API_KEY") or "").strip()
    from_addr = (os.environ.get("SIGNALFORGE_FROM_EMAIL") or "noreply@signalforge.example.com").strip()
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
