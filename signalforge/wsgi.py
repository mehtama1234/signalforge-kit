"""signalforge.wsgi — Production PEP 3333 WSGI Adapter for Gunicorn / Waitress / uWSGI with DoS Body Caps,
Structured JSON Access Logs (Zero PII), and Prometheus Latency Histograms.
"""
from __future__ import annotations

import http.client
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from signalforge.core import make_request_id

LATENCY_BUCKETS_MS = (5.0, 15.0, 50.0, 150.0, 500.0, 1000.0)


class RouteLatencyHistogram:
    """Thread-safe Prometheus-style latency histogram per HTTP route."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[Tuple[str, float], int] = {}
        self._counts: Dict[str, int] = {}
        self._sums: Dict[str, float] = {}

    def observe(self, route: str, latency_ms: float) -> None:
        with self._lock:
            self._counts[route] = self._counts.get(route, 0) + 1
            self._sums[route] = self._sums.get(route, 0.0) + latency_ms
            for b in LATENCY_BUCKETS_MS:
                if latency_ms <= b:
                    self._buckets[(route, b)] = self._buckets.get((route, b), 0) + 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP sf_http_request_duration_ms HTTP request latency histogram in milliseconds",
            "# TYPE sf_http_request_duration_ms histogram",
        ]
        with self._lock:
            for route, total in sorted(self._counts.items()):
                for b in LATENCY_BUCKETS_MS:
                    c = self._buckets.get((route, b), 0)
                    lines.append(f'sf_http_request_duration_ms_bucket{{route="{route}",le="{b}"}} {c}')
                lines.append(f'sf_http_request_duration_ms_bucket{{route="{route}",le="+Inf"}} {total}')
                lines.append(f'sf_http_request_duration_ms_sum{{route="{route}"}} {self._sums.get(route, 0.0):.3f}')
                lines.append(f'sf_http_request_duration_ms_count{{route="{route}"}} {total}')
        return "\n".join(lines) + "\n"


def build_wsgi_app(
    saas_app: Any,
    data_dir: Optional[Path] = None,
    max_body_bytes: int = 10 * 1024 * 1024,
    log_sink: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Tuple[Callable, Callable[[], None]]:
    """Wrap any SignalForge SaaSApp into a PEP 3333 WSGI callable suitable for Gunicorn/Waitress behind TLS.

    Returns `(wsgi_callable, shutdown_fn)`.
    """
    srv = saas_app.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    hist = RouteLatencyHistogram()

    def _emit_log(entry: Dict[str, Any]) -> None:
        if log_sink is not None:
            log_sink(entry)
        else:
            sys.stdout.write(json.dumps(entry, sort_keys=True) + "\n")
            sys.stdout.flush()

    def wsgi_app(environ: Dict[str, Any], start_response: Callable) -> Iterable[bytes]:
        t0 = time.perf_counter()
        method = str(environ.get("REQUEST_METHOD") or "GET").upper()
        path = str(environ.get("PATH_INFO") or "/")
        qs = str(environ.get("QUERY_STRING") or "")
        full_path = f"{path}?{qs}" if qs else path
        req_id = make_request_id(str(environ.get("HTTP_X_REQUEST_ID") or ""))

        # Strict Anti-DoS Content-Length enforcement
        try:
            content_len = int(environ.get("CONTENT_LENGTH") or "0")
        except ValueError:
            content_len = 0
        if content_len > max_body_bytes:
            body = json.dumps({"ok": False, "error": "payload_too_large", "max_body_bytes": max_body_bytes}).encode("utf-8")
            start_response(
                "413 Payload Too Large",
                [
                    ("Content-Type", "application/json; charset=utf-8"),
                    ("Content-Length", str(len(body))),
                    ("X-Request-Id", req_id),
                    ("X-Content-Type-Options", "nosniff"),
                ],
            )
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            hist.observe(path, ms)
            _emit_log({"event": "http_access", "request_id": req_id, "method": method, "path": path, "status": 413, "latency_ms": ms})
            return [body]

        req_body = environ["wsgi.input"].read(content_len) if (content_len > 0 and "wsgi.input" in environ) else b""
        fwd_headers: Dict[str, str] = {"X-Request-Id": req_id}
        if environ.get("CONTENT_TYPE"):
            fwd_headers["Content-Type"] = str(environ["CONTENT_TYPE"])
        for k, v in environ.items():
            if k.startswith("HTTP_") and k not in ("HTTP_HOST", "HTTP_CONTENT_LENGTH"):
                hname = k[5:].replace("_", "-").title()
                fwd_headers[hname] = str(v)

        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request(method, full_path, body=req_body if req_body else None, headers=fwd_headers)
            resp = conn.getresponse()
            raw = resp.read()
            status_code = resp.status
            reason = resp.reason
            resp_headers = [(k, v) for k, v in resp.getheaders() if k.lower() != "transfer-encoding"]
        finally:
            conn.close()

        # Enrich /metrics with Prometheus per-route latency histogram buckets
        if method == "GET" and path == "/metrics" and status_code == 200:
            raw = raw + b"\n" + hist.render_prometheus().encode("utf-8")
            resp_headers = [(k, v) for k, v in resp_headers if k.lower() != "content-length"]
            resp_headers.append(("Content-Length", str(len(raw))))

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        hist.observe(path, ms)
        _emit_log({"event": "http_access", "request_id": req_id, "method": method, "path": path, "status": status_code, "latency_ms": ms})

        start_response(f"{status_code} {reason}", resp_headers)
        return [raw]

    def shutdown() -> None:
        srv.shutdown()
        srv.server_close()

    return wsgi_app, shutdown
