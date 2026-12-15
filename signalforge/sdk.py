"""signalforge.sdk — Universal Zero-Dependency Python Client for Any SignalForge SaaS App."""
from __future__ import annotations

import http.client
import json
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class SignalForgeClient:
    """Zero-dependency HTTP/JSON/Binary client for any SignalForge SaaS application."""

    def __init__(self, base_url: str = "http://127.0.0.1:8400", api_key: str = "", timeout: float = 15.0) -> None:
        parsed = urlparse(base_url.rstrip("/"))
        self.scheme = parsed.scheme or "http"
        self.host = parsed.hostname or "127.0.0.1"
        self.port = parsed.port or (443 if self.scheme == "https" else 80)
        self.base_path = parsed.path.rstrip("/")
        self.timeout = float(timeout)
        self._token = ""
        self._api_key = api_key.strip()

    def use_api_key(self, api_key: str) -> None:
        self._api_key = api_key.strip()

    def _auth_headers(self) -> Dict[str, str]:
        if self._api_key:
            return {"X-API-Key": self._api_key}
        if self._token:
            return {"Authorization": f"Bearer {self._token}"}
        return {}

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, auth: bool = True) -> Dict[str, Any]:
        conn_cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(self.host, self.port, timeout=self.timeout)
        try:
            hdrs = self._auth_headers() if auth else {}
            raw = None
            if body is not None:
                raw = json.dumps(body).encode("utf-8")
                hdrs["Content-Type"] = "application/json"
            full = f"{self.base_path}{path}"
            conn.request(method, full, body=raw, headers=hdrs)
            resp = conn.getresponse()
            txt = resp.read().decode("utf-8")
            data = json.loads(txt) if txt else {}
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status} on {method} {full}: {data}")
            return data
        finally:
            conn.close()

    def healthz(self) -> Dict[str, Any]:
        return self._request("GET", "/healthz", auth=False)

    def register(self, email: str, password: str, role: str = "founder") -> Dict[str, Any]:
        res = self._request("POST", "/api/auth/register", {"email": email, "password": password, "role": role}, auth=False)
        if res.get("token"):
            self._token = str(res["token"])
        return res

    def login(self, email: str, password: str) -> Dict[str, Any]:
        res = self._request("POST", "/api/auth/login", {"email": email, "password": password}, auth=False)
        if res.get("token"):
            self._token = str(res["token"])
        return res

    def create_api_key(self, label: str = "SDK Key") -> Dict[str, Any]:
        return self._request("POST", "/api/keys", {"label": label})

    def list_api_keys(self) -> Dict[str, Any]:
        return self._request("GET", "/api/keys")

    def revoke_api_key(self, key_id: str) -> Dict[str, Any]:
        return self._request("DELETE", f"/api/keys/{key_id}")

    def run_history(self) -> Dict[str, Any]:
        return self._request("GET", "/api/runs/history")

    def verify_run(self, run_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/api/runs/{run_id}/verify")

    def create_webhook(self, url: str, events: Optional[List[str]] = None) -> Dict[str, Any]:
        return self._request("POST", "/api/webhooks", {"url": url, "events": events or ["run.completed"]})

    def test_webhook(self, webhook_id: str, event_type: str = "run.completed") -> Dict[str, Any]:
        return self._request("POST", "/api/webhooks/test", {"webhook_id": webhook_id, "event_type": event_type})

    def call(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._request(method.upper(), path if path.startswith("/") else f"/{path}", body=body)

    def download_bytes(self, path: str) -> bytes:
        conn_cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(self.host, self.port, timeout=self.timeout)
        try:
            full = f"{self.base_path}{path if path.startswith('/') else '/' + path}"
            conn.request("GET", full, headers=self._auth_headers())
            resp = conn.getresponse()
            raw = resp.read()
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status} on GET {full}: {raw.decode('utf-8', 'replace')}")
            return raw
        finally:
            conn.close()
