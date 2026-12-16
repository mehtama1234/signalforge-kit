"""signalforge.tprm — Third-Party Risk Management (TPRM) & Subprocessor Registry (SOC 2 CC9.2 / GDPR Art. 28 / HIPAA BAA)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from signalforge.evidence import build_branded_pdf


class SubprocessorRegistry:
    """SQLite WAL-backed subprocessor & vendor risk register with fail-closed BAA/DPA/region auditing and PDF 1.4 schedules."""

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
                CREATE TABLE IF NOT EXISTS sf_subprocessors (
                    vendor_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    region TEXT NOT NULL,
                    dpa_signed INTEGER NOT NULL DEFAULT 0,
                    baa_signed INTEGER NOT NULL DEFAULT 0,
                    soc2_status TEXT NOT NULL DEFAULT 'pending',
                    risk_tier TEXT NOT NULL DEFAULT 'MEDIUM',
                    status TEXT NOT NULL DEFAULT 'approved',
                    notes TEXT NOT NULL DEFAULT '',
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

    def register_vendor(
        self,
        vendor_id: str,
        name: str,
        category: str = "cloud_infra",
        region: str = "us-east-1",
        dpa_signed: bool = True,
        baa_signed: bool = False,
        soc2_status: str = "certified",
        risk_tier: str = "LOW",
        status: str = "approved",
        notes: str = "",
    ) -> Dict[str, Any]:
        vid = vendor_id.strip().lower()
        if not vid:
            raise ValueError("vendor_id_required")
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sf_subprocessors (
                    vendor_id, name, category, region, dpa_signed, baa_signed,
                    soc2_status, risk_tier, status, notes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(vendor_id) DO UPDATE SET
                    name = excluded.name,
                    category = excluded.category,
                    region = excluded.region,
                    dpa_signed = excluded.dpa_signed,
                    baa_signed = excluded.baa_signed,
                    soc2_status = excluded.soc2_status,
                    risk_tier = excluded.risk_tier,
                    status = excluded.status,
                    notes = excluded.notes,
                    updated_at = excluded.updated_at
                """,
                (
                    vid,
                    name.strip(),
                    category.strip().lower(),
                    region.strip().lower(),
                    1 if dpa_signed else 0,
                    1 if baa_signed else 0,
                    soc2_status.strip().lower(),
                    risk_tier.strip().upper(),
                    status.strip().lower(),
                    notes.strip(),
                    now,
                ),
            )
            self._conn.commit()
        return {"ok": True, "vendor_id": vid, "name": name.strip(), "region": region.strip().lower(), "status": status.strip().lower()}

    def suspend_vendor(self, vendor_id: str, reason: str = "Risk policy violation") -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE sf_subprocessors SET status = 'suspended', notes = ?, updated_at = ? WHERE vendor_id = ?",
                (reason.strip(), now, vendor_id.strip().lower()),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"vendor_not_found: {vendor_id}")
        return {"ok": True, "vendor_id": vendor_id.strip().lower(), "status": "suspended", "reason": reason.strip()}

    def list_vendors(self) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM sf_subprocessors ORDER BY vendor_id ASC").fetchall()
        vendors = [
            {
                "vendor_id": r["vendor_id"],
                "name": r["name"],
                "category": r["category"],
                "region": r["region"],
                "dpa_signed": bool(r["dpa_signed"]),
                "baa_signed": bool(r["baa_signed"]),
                "soc2_status": r["soc2_status"],
                "risk_tier": r["risk_tier"],
                "status": r["status"],
                "notes": r["notes"],
            }
            for r in rows
        ]
        out: Dict[str, Any] = {
            "ok": True,
            "schema": "signalforge.subprocessor_schedule.v1",
            "total_vendors": len(vendors),
            "approved_vendors": sum(1 for v in vendors if v["status"] == "approved"),
            "suspended_vendors": sum(1 for v in vendors if v["status"] == "suspended"),
            "vendors": vendors,
        }
        out["schedule_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()
        return out

    def audit_compliance(self, required_region: str = "", require_baa: bool = False, require_dpa: bool = True) -> Dict[str, Any]:
        """Fail-closed audit of all approved subprocessors against BAA, DPA, SOC 2, and regional sovereignty rules."""
        listing = self.list_vendors()
        findings: List[Dict[str, str]] = []
        req_reg = required_region.strip().lower()

        for v in listing["vendors"]:
            if v["status"] != "approved":
                continue
            if require_dpa and not v["dpa_signed"]:
                findings.append({"vendor_id": v["vendor_id"], "issue": "missing_signed_dpa"})
            if require_baa and not v["baa_signed"]:
                findings.append({"vendor_id": v["vendor_id"], "issue": "missing_signed_hipaa_baa"})
            if v["risk_tier"] == "HIGH" and v["soc2_status"] != "certified":
                findings.append({"vendor_id": v["vendor_id"], "issue": "high_risk_vendor_missing_soc2"})
            if req_reg and v["region"] != req_reg:
                findings.append({"vendor_id": v["vendor_id"], "issue": f"region_mismatch_{v['region']}_vs_{req_reg}"})

        passed = len(findings) == 0
        audit: Dict[str, Any] = {
            "ok": True,
            "schema": "signalforge.tprm_audit.v1",
            "passed": passed,
            "verdict": "COMPLIANT" if passed else "NON_COMPLIANT",
            "approved_vendors_checked": listing["approved_vendors"],
            "violations_count": len(findings),
            "violations": findings,
        }
        audit["audit_sha256"] = hashlib.sha256(json.dumps(audit, sort_keys=True).encode("utf-8")).hexdigest()
        return audit

    def export_schedule_pdf(self, issuer_name: str = "SignalForge Vendor Risk & TPRM") -> bytes:
        listing = self.list_vendors()
        kpi_rows = [
            ("Total Registered Vendors", str(listing["total_vendors"])),
            ("Approved Subprocessors", str(listing["approved_vendors"])),
            ("Suspended Vendors", str(listing["suspended_vendors"])),
            ("Schedule Schema", str(listing["schema"])),
        ]
        findings = [
            f"[{v['status'].upper()}] {v['name']} ({v['category']} · {v['region']}) | DPA={v['dpa_signed']} BAA={v['baa_signed']} SOC2={v['soc2_status']} Risk={v['risk_tier']}"
            for v in listing["vendors"]
        ] or ["No subprocessors registered."]
        return build_branded_pdf(
            title=f"{issuer_name} — Subprocessor Schedule",
            subtitle="SOC 2 CC9.2 · GDPR Art. 28 · HIPAA BAA Vendor Risk Register",
            verdict=f"APPROVED SUBPROCESSORS: {listing['approved_vendors']}",
            receipt_sha256=str(listing["schedule_sha256"]),
            kpi_rows=kpi_rows,
            findings=findings,
            charter_note="Cryptographically signed subprocessor & BAA/DPA attestation schedule.",
        )
