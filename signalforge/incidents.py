"""signalforge.incidents — Cryptographic Incident Command, CAPA Tracking & PDF 1.4 Postmortem Engine (SOC 2 CC7.4 / FDA CAPA)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from signalforge.evidence import build_branded_pdf

VALID_SEVERITIES = ("SEV-1", "SEV-2", "SEV-3", "SEV-4")
VALID_STATUSES = ("investigating", "identified", "mitigated", "resolved")


class IncidentStore:
    """SQLite WAL-backed incident response, CAPA tracking, and tamper-evident postmortem engine."""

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
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sf_incidents (
                    incident_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'investigating',
                    service_slug TEXT NOT NULL DEFAULT '',
                    linked_flag_key TEXT NOT NULL DEFAULT '',
                    summary TEXT NOT NULL DEFAULT '',
                    commander TEXT NOT NULL DEFAULT 'oncall',
                    opened_at REAL NOT NULL,
                    resolved_at REAL,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_incident_timeline (
                    entry_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    entry_sha256 TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sf_capa_actions (
                    capa_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    action_text TEXT NOT NULL,
                    due_date TEXT NOT NULL DEFAULT '',
                    preventive INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'open',
                    created_at REAL NOT NULL,
                    closed_at REAL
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

    def open_incident(
        self,
        title: str,
        severity: str = "SEV-2",
        service_slug: str = "",
        commander: str = "oncall_sre",
        summary: str = "",
        linked_flag_key: str = "",
    ) -> Dict[str, Any]:
        sev = severity.strip().upper()
        if sev not in VALID_SEVERITIES:
            raise ValueError(f"invalid_severity: {severity}")
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("incident_title_required")

        now = time.time()
        inc_id = f"inc_{uuid.uuid4().hex[:12]}"
        entry_id = f"evt_{uuid.uuid4().hex[:12]}"
        init_msg = f"Incident opened ({sev}): {summary.strip() or clean_title}"
        entry_sha = hashlib.sha256(f"{inc_id}|opened|{commander}|{init_msg}|{now}".encode("utf-8")).hexdigest()

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_incidents (
                    incident_id, title, severity, status, service_slug, linked_flag_key,
                    summary, commander, opened_at, updated_at
                ) VALUES (?, ?, ?, 'investigating', ?, ?, ?, ?, ?, ?)
                """,
                (inc_id, clean_title, sev, service_slug.strip(), linked_flag_key.strip(), summary.strip(), commander.strip(), now, now),
            )
            self._conn.execute(
                """
                INSERT INTO sf_incident_timeline (entry_id, incident_id, event_type, message, actor, entry_sha256, created_at)
                VALUES (?, ?, 'opened', ?, ?, ?, ?)
                """,
                (entry_id, inc_id, init_msg, commander.strip(), entry_sha, now),
            )
            self._conn.commit()
        return self.get_incident(inc_id)

    def append_timeline(
        self,
        incident_id: str,
        message: str,
        actor: str = "oncall_sre",
        status: Optional[str] = None,
        event_type: str = "update",
    ) -> Dict[str, Any]:
        inc_id = incident_id.strip()
        now = time.time()
        new_status = status.strip().lower() if status else None
        if new_status is not None and new_status not in VALID_STATUSES:
            raise ValueError(f"invalid_status: {status}")

        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_incidents WHERE incident_id = ?", (inc_id,)).fetchone()
            if row is None:
                raise KeyError(f"incident_not_found: {inc_id}")
            entry_id = f"evt_{uuid.uuid4().hex[:12]}"
            entry_sha = hashlib.sha256(f"{inc_id}|{event_type}|{actor}|{message}|{now}".encode("utf-8")).hexdigest()
            self._conn.execute(
                """
                INSERT INTO sf_incident_timeline (entry_id, incident_id, event_type, message, actor, entry_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (entry_id, inc_id, event_type.strip(), message.strip(), actor.strip(), entry_sha, now),
            )
            if new_status is not None:
                resolved_at = now if new_status == "resolved" else row["resolved_at"]
                self._conn.execute(
                    "UPDATE sf_incidents SET status = ?, resolved_at = ?, updated_at = ? WHERE incident_id = ?",
                    (new_status, resolved_at, now, inc_id),
                )
            else:
                self._conn.execute("UPDATE sf_incidents SET updated_at = ? WHERE incident_id = ?", (now, inc_id))
            self._conn.commit()
        return self.get_incident(inc_id)

    def add_capa(
        self,
        incident_id: str,
        owner: str,
        action_text: str,
        due_date: str = "",
        preventive: bool = True,
    ) -> Dict[str, Any]:
        inc_id = incident_id.strip()
        now = time.time()
        capa_id = f"capa_{uuid.uuid4().hex[:10]}"
        with self._lock:
            row = self._conn.execute("SELECT incident_id FROM sf_incidents WHERE incident_id = ?", (inc_id,)).fetchone()
            if row is None:
                raise KeyError(f"incident_not_found: {inc_id}")
            self._conn.execute(
                """
                INSERT INTO sf_capa_actions (capa_id, incident_id, owner, action_text, due_date, preventive, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'open', ?)
                """,
                (capa_id, inc_id, owner.strip(), action_text.strip(), due_date.strip(), 1 if preventive else 0, now),
            )
            self._conn.commit()
        return {"ok": True, "capa_id": capa_id, "incident_id": inc_id, "owner": owner.strip(), "status": "open"}

    def close_capa(self, capa_id: str) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE sf_capa_actions SET status = 'verified_closed', closed_at = ? WHERE capa_id = ?",
                (now, capa_id.strip()),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"capa_not_found: {capa_id}")
        return {"ok": True, "capa_id": capa_id.strip(), "status": "verified_closed", "closed_at": now}

    def get_incident(self, incident_id: str) -> Dict[str, Any]:
        inc_id = incident_id.strip()
        with self._lock:
            row = self._conn.execute("SELECT * FROM sf_incidents WHERE incident_id = ?", (inc_id,)).fetchone()
            if row is None:
                raise KeyError(f"incident_not_found: {inc_id}")
            timeline = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT * FROM sf_incident_timeline WHERE incident_id = ? ORDER BY created_at ASC, rowid ASC",
                    (inc_id,),
                ).fetchall()
            ]
            capas = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT * FROM sf_capa_actions WHERE incident_id = ? ORDER BY created_at ASC, rowid ASC",
                    (inc_id,),
                ).fetchall()
            ]
        mttr = round(max(0.0, float(row["resolved_at"]) - float(row["opened_at"])), 2) if row["resolved_at"] else None
        payload: Dict[str, Any] = {
            "ok": True,
            "schema": "signalforge.incident_dossier.v1",
            "incident_id": row["incident_id"],
            "title": row["title"],
            "severity": row["severity"],
            "status": row["status"],
            "service_slug": row["service_slug"],
            "linked_flag_key": row["linked_flag_key"],
            "summary": row["summary"],
            "commander": row["commander"],
            "opened_at": row["opened_at"],
            "resolved_at": row["resolved_at"],
            "mttr_seconds": mttr,
            "timeline": timeline,
            "capas": capas,
        }
        payload["dossier_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return payload

    def list_incidents(self, limit: int = 50) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM sf_incidents ORDER BY opened_at DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
            capa_rows = self._conn.execute("SELECT status FROM sf_capa_actions").fetchall()
        items = [dict(r) for r in rows]
        resolved_mttrs = [max(0.0, float(r["resolved_at"]) - float(r["opened_at"])) for r in items if r["resolved_at"]]
        open_sev12 = sum(1 for r in items if r["status"] != "resolved" and r["severity"] in ("SEV-1", "SEV-2"))
        capa_total = len(capa_rows)
        capa_closed = sum(1 for c in capa_rows if c["status"] == "verified_closed")
        return {
            "ok": True,
            "schema": "signalforge.incident_summary.v1",
            "total_incidents": len(items),
            "open_sev1_sev2": open_sev12,
            "avg_mttr_seconds": round(sum(resolved_mttrs) / len(resolved_mttrs), 2) if resolved_mttrs else 0.0,
            "capa_total": capa_total,
            "capa_verified_closed": capa_closed,
            "incidents": items,
        }

    def export_postmortem_pdf(self, incident_id: str, issuer_name: str = "SignalForge Incident Command") -> bytes:
        dossier = self.get_incident(incident_id)
        kpi_rows = [
            ("Incident ID", str(dossier["incident_id"])),
            ("Severity / Status", f"{dossier['severity']} · {str(dossier['status']).upper()}"),
            ("Service / Flag", f"{dossier['service_slug'] or 'platform'} / {dossier['linked_flag_key'] or 'none'}"),
            ("Commander", str(dossier["commander"])),
            ("MTTR (seconds)", str(dossier["mttr_seconds"]) if dossier["mttr_seconds"] is not None else "OPEN"),
            ("CAPA Actions", f"{len(dossier['capas'])} tracked"),
        ]
        findings = [f"[Timeline] ({t['event_type']}) {t['actor']}: {t['message']}" for t in dossier["timeline"][:8]]
        findings.extend(
            f"[CAPA:{c['status']}] ({c['owner']}) {c['action_text']}"
            for c in dossier["capas"][:6]
        )
        return build_branded_pdf(
            title=f"{issuer_name} — Postmortem & CAPA Dossier",
            subtitle=f"{dossier['title']} ({dossier['incident_id']})",
            verdict=f"{dossier['severity']} · {str(dossier['status']).upper()}",
            receipt_sha256=str(dossier["dossier_sha256"]),
            kpi_rows=kpi_rows,
            findings=findings,
            charter_note="Tamper-evident SOC 2 CC7.4 / CAPA postmortem generated with canonical SHA-256 dossier digest.",
        )
