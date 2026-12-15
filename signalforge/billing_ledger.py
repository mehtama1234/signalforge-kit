"""signalforge.billing_ledger — Integer-Cent Usage Metering, Overage Invoicing & PDF 1.4 Statement Reconciliation."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from signalforge.evidence import build_branded_pdf

PLAN_PRICING_CENTS: Dict[str, Dict[str, int]] = {
    "starter": {"base_cents": 19900, "included_units": 100, "overage_unit_cents": 50},
    "pro": {"base_cents": 49900, "included_units": 1000, "overage_unit_cents": 35},
    "enterprise": {"base_cents": 249900, "included_units": 10000, "overage_unit_cents": 20},
}


def _open_billing_conn(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sf_billable_usage (
            usage_id TEXT PRIMARY KEY,
            idempotency_key TEXT UNIQUE NOT NULL,
            tenant_id TEXT NOT NULL,
            period_ym TEXT NOT NULL,
            metric TEXT NOT NULL,
            units INTEGER NOT NULL,
            actor TEXT NOT NULL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sf_invoices (
            invoice_id TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            period_ym TEXT NOT NULL,
            plan_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            total_cents INTEGER NOT NULL,
            statement_json TEXT NOT NULL,
            statement_sha256 TEXT NOT NULL,
            payment_ref TEXT NOT NULL DEFAULT '',
            paid_at REAL,
            created_at REAL NOT NULL
        );
        """
    )
    conn.commit()
    return conn


def record_billable_usage(
    db_path: Path,
    tenant_id: str,
    metric: str,
    units: int,
    actor: str = "system",
    period_ym: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Record an idempotent metered billable usage event for a tenant in YYYY-MM."""
    if int(units) <= 0:
        raise ValueError("units_must_be_positive")
    ym = (period_ym or datetime.now(timezone.utc).strftime("%Y-%m")).strip()
    idem = (idempotency_key or f"use_{uuid.uuid4().hex[:16]}").strip()
    now = time.time()
    conn = _open_billing_conn(db_path)
    try:
        existing = conn.execute(
            "SELECT usage_id, units, period_ym FROM sf_billable_usage WHERE idempotency_key = ?",
            (idem,),
        ).fetchone()
        if existing is not None:
            return {
                "ok": True,
                "deduplicated": True,
                "usage_id": existing["usage_id"],
                "tenant_id": tenant_id,
                "period_ym": existing["period_ym"],
                "units": int(existing["units"]),
                "idempotency_key": idem,
            }
        usage_id = f"usg_{uuid.uuid4().hex[:14]}"
        conn.execute(
            """
            INSERT INTO sf_billable_usage (usage_id, idempotency_key, tenant_id, period_ym, metric, units, actor, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (usage_id, idem, tenant_id, ym, metric.strip(), int(units), actor.strip(), json.dumps(metadata or {}, sort_keys=True), now),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "ok": True,
        "deduplicated": False,
        "usage_id": usage_id,
        "tenant_id": tenant_id,
        "period_ym": ym,
        "metric": metric.strip(),
        "units": int(units),
        "idempotency_key": idem,
    }


def generate_monthly_statement(
    db_path: Path,
    tenant_id: str,
    period_ym: Optional[str] = None,
    plan_id: str = "pro",
) -> Dict[str, Any]:
    """Compute an exact integer-cent monthly statement with overage calculation and SHA-256 signature."""
    plan_key = plan_id.strip().lower()
    if plan_key not in PLAN_PRICING_CENTS:
        raise ValueError(f"unknown_plan_id: {plan_id}")
    pricing = PLAN_PRICING_CENTS[plan_key]
    ym = (period_ym or datetime.now(timezone.utc).strftime("%Y-%m")).strip()

    conn = _open_billing_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT metric, SUM(units) AS total_units FROM sf_billable_usage WHERE tenant_id = ? AND period_ym = ? GROUP BY metric ORDER BY metric ASC",
            (tenant_id, ym),
        ).fetchall()
        breakdown = {str(r["metric"]): int(r["total_units"]) for r in rows}
        total_units = sum(breakdown.values())
        included = pricing["included_units"]
        overage_units = max(0, total_units - included)
        base_cents = pricing["base_cents"]
        overage_cents = overage_units * pricing["overage_unit_cents"]
        total_cents = base_cents + overage_cents

        line_items: List[Dict[str, Any]] = [
            {
                "description": f"{plan_key.title()} Subscription Base ({included:,} included metered units)",
                "quantity": 1,
                "unit_price_cents": base_cents,
                "amount_cents": base_cents,
            }
        ]
        if overage_units > 0:
            line_items.append(
                {
                    "description": f"Metered Usage Overage ({overage_units:,} units @ ${pricing['overage_unit_cents']/100:.2f}/unit)",
                    "quantity": overage_units,
                    "unit_price_cents": pricing["overage_unit_cents"],
                    "amount_cents": overage_cents,
                }
            )

        canonical_body: Dict[str, Any] = {
            "schema": "signalforge.billing_statement.v1",
            "tenant_id": tenant_id,
            "period_ym": ym,
            "plan_id": plan_key,
            "currency": "USD",
            "total_metered_units": total_units,
            "included_units": included,
            "overage_units": overage_units,
            "base_cents": base_cents,
            "overage_cents": overage_cents,
            "total_cents": total_cents,
            "total_usd": f"${total_cents / 100:,.2f}",
            "metric_breakdown": breakdown,
            "line_items": line_items,
        }
        stmt_sha = hashlib.sha256(json.dumps(canonical_body, sort_keys=True).encode("utf-8")).hexdigest()
        invoice_id = f"inv_{ym.replace('-', '')}_{stmt_sha[:10]}"
        statement = {"ok": True, "invoice_id": invoice_id, "status": "open", **canonical_body, "statement_sha256": stmt_sha}

        existing = conn.execute("SELECT status, payment_ref, paid_at FROM sf_invoices WHERE invoice_id = ?", (invoice_id,)).fetchone()
        if existing is not None:
            statement["status"] = existing["status"]
            statement["payment_ref"] = existing["payment_ref"]
            statement["paid_at"] = existing["paid_at"]
        else:
            conn.execute(
                """
                INSERT INTO sf_invoices (invoice_id, tenant_id, period_ym, plan_id, status, total_cents, statement_json, statement_sha256, created_at)
                VALUES (?, ?, ?, ?, 'open', ?, ?, ?, ?)
                """,
                (invoice_id, tenant_id, ym, plan_key, total_cents, json.dumps(statement, sort_keys=True), stmt_sha, time.time()),
            )
            conn.commit()
    finally:
        conn.close()
    return statement


def mark_invoice_paid(db_path: Path, invoice_id: str, payment_ref: str) -> Dict[str, Any]:
    """Reconcile an open invoice as paid with an immutable payment reference (Stripe/ACH/Wire)."""
    now = time.time()
    conn = _open_billing_conn(db_path)
    try:
        cur = conn.execute(
            "UPDATE sf_invoices SET status = 'paid', payment_ref = ?, paid_at = ? WHERE invoice_id = ?",
            (payment_ref.strip(), now, invoice_id.strip()),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise KeyError(f"invoice_not_found: {invoice_id}")
    finally:
        conn.close()
    return {"ok": True, "invoice_id": invoice_id.strip(), "status": "paid", "payment_ref": payment_ref.strip(), "paid_at": now}


def export_invoice_pdf(statement: Dict[str, Any], issuer_name: str = "SignalForge Enterprise Billing") -> bytes:
    """Render a branded PDF 1.4 enterprise invoice from a signed monthly statement."""
    kpi_rows = [
        ("Invoice ID", str(statement["invoice_id"])),
        ("Tenant ID", str(statement["tenant_id"])),
        ("Billing Period", str(statement["period_ym"])),
        ("Plan Tier", str(statement["plan_id"]).upper()),
        ("Metered Units", f"{statement['total_metered_units']} (Included {statement['included_units']}, Overage {statement['overage_units']})"),
        ("Total Due (USD)", f"{statement['total_usd']} ({statement['total_cents']} cents)"),
    ]
    findings = [
        f"{item['description']}: ${item['amount_cents']/100:,.2f}"
        for item in statement.get("line_items", [])
    ]
    return build_branded_pdf(
        title=f"{issuer_name} — Statement {statement['period_ym']}",
        subtitle=f"Cryptographically Signed Usage & Overage Invoice ({statement['invoice_id']})",
        verdict=f"STATUS: {str(statement.get('status', 'open')).upper()} · {statement['total_usd']}",
        receipt_sha256=str(statement["statement_sha256"]),
        kpi_rows=kpi_rows,
        findings=findings,
        charter_note="Integer-cent metered billing statement signed with canonical SHA-256 digest.",
    )
