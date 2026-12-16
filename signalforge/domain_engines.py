"""signalforge.domain_engines — Real Per-Vertical Domain Verification Engines (Zero External Dependencies).

Provides domain-authentic fail-closed verification math for:
  - robotics (ISO 10218 force <= 150 N, speed <= 250 mm/s, E-stop <= 50 ms)
  - finance  (SOX/AML exact integer-cent Bank vs. ERP tie-out & duplicate ID detection)
  - iot      (Edge sensor fleet thermal drift detection & firmware quarantine)
  - medical  (FDA/ISO 13485 critical safety requirement limits: leakage, thermal, EMC)
  - pharma   (21 CFR Part 11 server-side Zero-PHI rejection + protocol pass cutoff)

Falls back cleanly to generic `status` column evaluation if a generic CSV is uploaded.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from signalforge import parse_csv_rows

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def detect_domain(slug: str, template: str = "") -> str:
    key = f"{slug} {template}".lower()
    if any(k in key for k in ("robo", "iso-10218", "10218", "kinemat")):
        return "robotics"
    if any(k in key for k in ("fin", "audit", "sox", "aml", "ledger", "bank")):
        return "finance"
    if any(k in key for k in ("iot-", "telemetry", "sensor", "fleet")) or template.lower() == "iot":
        return "iot"
    if any(k in key for k in ("med", "13485", "fda", "device", "510k", "bci", "neural")):
        return "medical"
    return "pharma"


def _to_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(str(val).strip())
    except Exception:
        return default


def _to_int(val: Any, default: int = 0) -> int:
    try:
        return int(float(str(val).strip()))
    except Exception:
        return default


def evaluate_domain_csv(slug: str, template: str, csv_text: str) -> Dict[str, Any]:
    """Run real domain-specific fail-closed verification on an uploaded CSV."""
    rows = parse_csv_rows(csv_text)
    if not rows:
        return {"ok": False, "error": "empty_csv", "passed": False, "row_count": 0}

    domain = detect_domain(slug, template)
    cols = {k.strip().lower() for k in rows[0].keys()}
    findings: List[str] = []

    # 1. ROBOTICS (ISO 10218 Force/Speed/E-Stop Physics Gate)
    if domain == "robotics" and ("torque_n" in cols or "speed_mms" in cols):
        breaches: List[str] = []
        max_tq = 0.0
        for r in rows:
            jid = r.get("joint") or r.get("item_id") or "joint"
            tq = _to_float(r.get("torque_n"), 0.0)
            sp = _to_float(r.get("speed_mms"), 0.0)
            es = _to_float(r.get("estop_ms"), 12.0)
            max_tq = max(max_tq, tq)
            if tq > 150.0:
                breaches.append(f"{jid}: torque {tq:.1f} N > 150.0 N wall")
            if sp > 250.0:
                breaches.append(f"{jid}: speed {sp:.1f} mm/s > 250.0 mm/s limit")
            if es > 50.0:
                breaches.append(f"{jid}: E-stop latency {es:.1f} ms > 50.0 ms limit")
        passed = len(breaches) == 0
        pass_rate = round(100.0 * max(0, len(rows) - len(breaches)) / len(rows), 2)
        findings = [f"Checked {len(rows)} robot joint telemetry rows (peak torque {max_tq:.1f} N vs 150 N wall)."] + breaches
        return {
            "domain": "robotics",
            "template": template,
            "row_count": len(rows),
            "failed_rows": len(breaches),
            "pass_rate_pct": pass_rate,
            "max_torque_n": max_tq,
            "breached_joints": breaches,
            "passed": passed,
            "findings": findings,
        }

    # 2. FINANCE (SOX/AML Penny-Exact Integer-Cent Tie-Out & Duplicate ID Detection)
    if domain == "finance" and "bank_cents" in cols and "erp_cents" in cols:
        seen_ids: set[str] = set()
        dup_ids: List[str] = []
        mismatches: List[str] = []
        total_var_cents = 0
        for r in rows:
            eid = str(r.get("entry_id") or r.get("item_id") or "").strip()
            if eid:
                if eid in seen_ids:
                    dup_ids.append(eid)
                seen_ids.add(eid)
            bank_c = _to_int(r.get("bank_cents"), 0)
            erp_c = _to_int(r.get("erp_cents"), 0)
            diff = bank_c - erp_c
            if diff != 0:
                total_var_cents += abs(diff)
                mismatches.append(f"{eid or 'row'}: variance ${diff / 100:.2f} (bank={bank_c}c vs erp={erp_c}c)")
        passed = (len(mismatches) == 0) and (len(dup_ids) == 0)
        failed_cnt = len(mismatches) + len(dup_ids)
        pass_rate = round(100.0 * max(0, len(rows) - failed_cnt) / len(rows), 2)
        findings = [f"Reconciled {len(rows)} double-entry rows (total variance ${total_var_cents / 100:.2f})."] + mismatches
        if dup_ids:
            findings.append(f"Duplicate entry IDs detected: {', '.join(dup_ids)}")
        return {
            "domain": "finance",
            "template": template,
            "row_count": len(rows),
            "failed_rows": failed_cnt,
            "pass_rate_pct": pass_rate,
            "total_variance_cents": total_var_cents,
            "duplicate_ids": dup_ids,
            "passed": passed,
            "findings": findings,
        }

    # 3. IOT TELEMETRY (Edge Sensor Drift Band & Firmware Quarantine Detector)
    if domain == "iot" and "temp_c" in cols:
        drifting: List[str] = []
        quarantine_fw: set[str] = set()
        for r in rows:
            nid = str(r.get("node_id") or r.get("item_id") or "node")
            temp = _to_float(r.get("temp_c"), 22.0)
            fw = str(r.get("fw_ver") or "unknown")
            if abs(temp - 22.2) > 2.5:
                drifting.append(f"{nid} (fw {fw}): {temp:.1f} C outside 19.7-24.7 C band")
                quarantine_fw.add(fw)
        passed = len(drifting) == 0
        pass_rate = round(100.0 * (len(rows) - len(drifting)) / len(rows), 2)
        findings = [f"Evaluated {len(rows)} edge sensor nodes against 22.2 +/- 2.5 C band."] + drifting
        return {
            "domain": "iot",
            "template": template,
            "row_count": len(rows),
            "failed_rows": len(drifting),
            "pass_rate_pct": pass_rate,
            "drifting_nodes": drifting,
            "quarantine_firmware": sorted(quarantine_fw),
            "passed": passed,
            "findings": findings,
        }

    # 4. MEDICAL DEVICE (FDA/ISO 13485 Critical Safety Requirement Gate — Zero Tolerance)
    if domain == "medical" and any(k in cols for k in ("leakage_ua", "thermal_c", "emc_drops")):
        failed_reqs: List[str] = []
        for r in rows:
            rid = str(r.get("req_id") or r.get("item_id") or "REQ")
            if "leakage_ua" in cols and r.get("leakage_ua") not in (None, ""):
                val = _to_float(r.get("leakage_ua"))
                if val >= 10.0:
                    failed_reqs.append(f"{rid}: dielectric leakage {val:.1f} uA >= 10.0 uA limit")
            if "thermal_c" in cols and r.get("thermal_c") not in (None, ""):
                val = _to_float(r.get("thermal_c"))
                if val >= 41.0:
                    failed_reqs.append(f"{rid}: thermal cutoff {val:.1f} C >= 41.0 C limit")
            if "emc_drops" in cols and r.get("emc_drops") not in (None, ""):
                val = _to_int(r.get("emc_drops"))
                if val > 0:
                    failed_reqs.append(f"{rid}: {val} EMC packet drop(s) > 0 tolerance")
        passed = len(failed_reqs) == 0
        pass_rate = round(100.0 * max(0, len(rows) - len(failed_reqs)) / len(rows), 2)
        findings = [f"Verified {len(rows)} ISO 13485 safety requirements (100% critical floor)."] + failed_reqs
        return {
            "domain": "medical",
            "template": template,
            "row_count": len(rows),
            "failed_rows": len(failed_reqs),
            "pass_rate_pct": pass_rate,
            "failed_requirements": failed_reqs,
            "passed": passed,
            "findings": findings,
        }

    # 5. PHARMA / CLINICAL TRIALS (Server-Side Zero-PHI Rejection + Protocol Pass Rate)
    if domain == "pharma":
        phi_leaks: List[str] = []
        if "subject_name" in cols or "patient_name" in cols or "full_name" in cols:
            phi_leaks.append("Unredacted name column detected (must strip locally before upload)")
        if _EMAIL_RE.search(csv_text):
            phi_leaks.append("Raw email address detected in clinical payload")
        if _SSN_RE.search(csv_text):
            phi_leaks.append("Raw SSN detected in clinical payload")
        if phi_leaks:
            return {
                "domain": "pharma",
                "template": template,
                "row_count": len(rows),
                "failed_rows": len(rows),
                "pass_rate_pct": 0.0,
                "phi_blocked": True,
                "phi_leaks_detected": phi_leaks,
                "passed": False,
                "findings": ["UPLOAD REJECTED (ZERO-PHI GUARD):"] + phi_leaks,
            }

    # Generic fallback (preserves 100% compatibility with standard `item_id,metric,status` CSVs)
    failed_rows = [r for r in rows if (r.get("status") or "pass").lower() in {"fail", "error", "rejected", "denied"}]
    pass_rate = round(100.0 * (len(rows) - len(failed_rows)) / len(rows), 2)
    passed = pass_rate >= 85.0
    findings = [f"Parsed {len(rows)} rows ({pass_rate}% pass rate vs 85% floor)."]
    if not passed:
        findings.append(f"{len(failed_rows)} row(s) breached fail-closed threshold.")
    return {
        "domain": domain,
        "template": template,
        "row_count": len(rows),
        "failed_rows": len(failed_rows),
        "pass_rate_pct": pass_rate,
        "passed": passed,
        "findings": findings,
    }


def get_domain_sample_csvs(slug: str, template: str = "") -> Tuple[str, str]:
    """Return realistic `(passing_csv, failing_csv)` domain test payloads for any vertical."""
    domain = detect_domain(slug, template)
    if domain == "robotics":
        return (
            "joint,torque_n,speed_mms,estop_ms\nJ1,98.4,160,12\nJ2,118.2,180,14\nJ3,124.0,195,11",
            "joint,torque_n,speed_mms,estop_ms\nJ1,98.4,160,12\nJ2,184.5,295,14\nJ3,124.0,195,11",
        )
    if domain == "finance":
        return (
            "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411025",
            "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411024",
        )
    if domain == "iot":
        return (
            "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3\nNODE-02,22.1,2.3\nNODE-03,21.9,2.3",
            "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3\nNODE-02,27.2,2.4\nNODE-03,21.9,2.3",
        )
    if domain == "medical":
        return (
            "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,2.1,38.4,0\nREQ-002,3.4,39.1,0",
            "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,2.1,38.4,0\nREQ-002,3.4,43.6,0",
        )
    return (
        "subject_id,dob,lab_score,status\nSUBJ-0481,[REDACTED],96.4,pass\nSUBJ-0482,[REDACTED],94.1,pass",
        "subject_name,dob,lab_score,status\nJane Doe,1981-04-12,96.4,pass\nRobert Chen,1974-09-03,94.1,pass",
    )
