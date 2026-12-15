"""signalforge.outbox — Transactional Event Outbox, Exponential Backoff & Dead-Letter Queue (DLQ) Replay Engine."""
from __future__ import annotations

import hashlib
import http.client
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from signalforge.keys import KeyRing


def _default_http_transport(url: str, payload_bytes: bytes, headers: Dict[str, str], timeout: float = 5.0) -> Tuple[int, str]:
    parsed = urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"
    conn_cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(host, port, timeout=timeout)
    try:
        req_headers = dict(headers)
        req_headers.setdefault("Content-Type", "application/json")
        req_headers["Content-Length"] = str(len(payload_bytes))
        conn.request("POST", path, body=payload_bytes, headers=req_headers)
        resp = conn.getresponse()
        body = resp.read(512).decode("utf-8", errors="replace")
        return int(resp.status), body
    except Exception as exc:
        return 0, str(exc)
    finally:
        conn.close()


class EventOutbox:
    """SQLite WAL-backed transactional event outbox with KeyRing HMAC signing, exponential backoff, and DLQ replay."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sf_event_outbox (
                    event_id TEXT PRIMARY KEY,
                    idempotency_key TEXT UNIQUE NOT NULL,
                    tenant_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    target_url TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    next_attempt_at REAL NOT NULL,
                    last_status_code INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def enqueue(
        self,
        tenant_id: str,
        event_type: str,
        target_url: str,
        payload: Dict[str, Any],
        idempotency_key: Optional[str] = None,
        max_attempts: int = 3,
    ) -> Dict[str, Any]:
        """Atomically enqueue an idempotent outbound event for reliable signed delivery."""
        now = time.time()
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        payload_sha = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
        idem = (idempotency_key or f"idem_{uuid.uuid4().hex[:16]}").strip()

        with self._lock:
            existing = self._conn.execute(
                "SELECT event_id, status, payload_sha256 FROM sf_event_outbox WHERE idempotency_key = ?",
                (idem,),
            ).fetchone()
            if existing is not None:
                return {
                    "ok": True,
                    "deduplicated": True,
                    "event_id": existing["event_id"],
                    "idempotency_key": idem,
                    "status": existing["status"],
                    "payload_sha256": existing["payload_sha256"],
                }

            event_id = f"evt_{uuid.uuid4().hex[:14]}"
            self._conn.execute(
                """
                INSERT INTO sf_event_outbox (
                    event_id, idempotency_key, tenant_id, event_type, target_url,
                    payload_json, payload_sha256, status, attempts, max_attempts,
                    next_attempt_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 0, ?, ?, ?, ?)
                """,
                (event_id, idem, tenant_id, event_type, target_url, payload_json, payload_sha, int(max_attempts), now, now, now),
            )
            self._conn.commit()
        return {
            "ok": True,
            "deduplicated": False,
            "event_id": event_id,
            "idempotency_key": idem,
            "status": "pending",
            "payload_sha256": payload_sha,
        }

    def process_batch(
        self,
        keyring: Optional[KeyRing] = None,
        limit: int = 25,
        now_ts: Optional[float] = None,
        base_backoff_sec: float = 2.0,
        transport: Optional[Callable[[str, bytes, Dict[str, str]], Tuple[int, str]]] = None,
    ) -> Dict[str, Any]:
        """Deliver due pending/retrying events with KeyRing signatures; move exhausted events to dead_letter."""
        now = time.time() if now_ts is None else float(now_ts)
        send_fn = transport or _default_http_transport
        owns_kr = keyring is None
        kr = keyring if keyring is not None else KeyRing(self.db_path)

        delivered = 0
        retried = 0
        dead_lettered = 0
        results: List[Dict[str, Any]] = []

        try:
            with self._lock:
                rows = self._conn.execute(
                    """
                    SELECT * FROM sf_event_outbox
                    WHERE status IN ('pending', 'retrying') AND next_attempt_at <= ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT ?
                    """,
                    (now, int(limit)),
                ).fetchall()

            for r in rows:
                payload_bytes = r["payload_json"].encode("utf-8")
                sig_info = kr.sign_webhook(payload_bytes, timestamp=int(now))
                headers = {
                    "X-SignalForge-Event-Id": r["event_id"],
                    "X-SignalForge-Event-Type": r["event_type"],
                    "X-SignalForge-Idempotency-Key": r["idempotency_key"],
                    "X-SignalForge-Signature": sig_info["signature"],
                }
                status_code, resp_text = send_fn(r["target_url"], payload_bytes, headers)
                new_attempts = int(r["attempts"]) + 1
                max_att = int(r["max_attempts"])

                if 200 <= int(status_code) < 300:
                    new_status = "delivered"
                    next_at = now
                    err = ""
                    delivered += 1
                elif new_attempts >= max_att:
                    new_status = "dead_letter"
                    next_at = now
                    err = f"http_{status_code}: {resp_text[:180]}"
                    dead_lettered += 1
                else:
                    new_status = "retrying"
                    next_at = now + (float(base_backoff_sec) * (2 ** (new_attempts - 1)))
                    err = f"http_{status_code}: {resp_text[:180]}"
                    retried += 1

                with self._lock:
                    self._conn.execute(
                        """
                        UPDATE sf_event_outbox
                        SET status = ?, attempts = ?, next_attempt_at = ?, last_status_code = ?, last_error = ?, updated_at = ?
                        WHERE event_id = ?
                        """,
                        (new_status, new_attempts, next_at, int(status_code), err, time.time(), r["event_id"]),
                    )
                    self._conn.commit()
                results.append(
                    {
                        "event_id": r["event_id"],
                        "status": new_status,
                        "attempts": new_attempts,
                        "status_code": int(status_code),
                    }
                )
        finally:
            if owns_kr:
                kr.close()

        return {
            "ok": True,
            "processed": len(results),
            "delivered": delivered,
            "retried": retried,
            "dead_lettered": dead_lettered,
            "results": results,
        }

    def replay_dead_letter(self, event_id: str) -> Dict[str, Any]:
        """Reset a dead-lettered event back to pending for immediate replay."""
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                """
                UPDATE sf_event_outbox
                SET status = 'pending', attempts = 0, next_attempt_at = ?, last_error = '', updated_at = ?
                WHERE event_id = ? AND status = 'dead_letter'
                """,
                (now, now, event_id),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"dead_letter_event_not_found: {event_id}")
        return {"ok": True, "event_id": event_id, "status": "pending", "replayed_at": now}

    def metrics(self) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM sf_event_outbox GROUP BY status"
            ).fetchall()
        counts = {"pending": 0, "retrying": 0, "delivered": 0, "dead_letter": 0}
        for r in rows:
            counts[str(r["status"])] = int(r["cnt"])
        return {
            "schema": "signalforge.outbox_metrics.v1",
            "total": sum(counts.values()),
            **counts,
        }
