"""signalforge.stripe_live — Zero-Dependency Stripe Checkout & Timestamp-Verified Webhook Reconciliation.

Works in safe dry-run mode when STRIPE_SECRET_KEY is unset, and calls live Stripe HTTPS APIs when configured.
Enforces HMAC-SHA256 signature + replay-window timestamp checks (`t=...,v1=...`) and reconciles paid invoices
directly into `signalforge.billing_ledger`.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

from signalforge.billing_ledger import mark_invoice_paid


def verify_stripe_signature_strict(
    raw_body: bytes,
    sig_header: str,
    webhook_secret: str,
    tolerance_seconds: int = 300,
    now_ts: Optional[float] = None,
) -> bool:
    """Verify Stripe `t=...,v1=...` HMAC-SHA256 header with replay-attack timestamp tolerance."""
    if not sig_header or not webhook_secret:
        return False
    parts: Dict[str, str] = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts[k.strip()] = v.strip()
    if "t" not in parts or "v1" not in parts:
        return False
    try:
        ts = int(parts["t"])
    except ValueError:
        return False
    now = time.time() if now_ts is None else float(now_ts)
    if abs(now - ts) > float(tolerance_seconds):
        return False
    signed = f"{ts}.".encode("ascii") + raw_body
    expected = hmac.new(webhook_secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(parts["v1"], expected)


class StripeLiveClient:
    """Zero-dependency Stripe Checkout Session client with automatic dry-run fallback."""

    def __init__(self, secret_key: str = "", api_base: str = "https://api.stripe.com") -> None:
        self.secret_key = (secret_key or os.environ.get("STRIPE_SECRET_KEY") or "").strip()
        self.api_base = api_base.rstrip("/")

    @property
    def is_live_configured(self) -> bool:
        return bool(self.secret_key)

    def create_checkout_session(
        self,
        tenant_id: str,
        plan_id: str,
        amount_cents: int,
        success_url: str,
        cancel_url: str,
        invoice_id: str = "",
    ) -> Dict[str, Any]:
        if not self.secret_key:
            return {
                "ok": True,
                "mode": "dry_run",
                "session_id": f"cs_test_{hashlib.sha256(f'{tenant_id}:{plan_id}:{amount_cents}'.encode()).hexdigest()[:16]}",
                "checkout_url": f"{success_url}?session_id=dry_run&tenant_id={urllib.parse.quote(tenant_id)}",
                "amount_cents": int(amount_cents),
                "plan_id": plan_id,
                "invoice_id": invoice_id,
            }

        form = urllib.parse.urlencode({
            "mode": "payment",
            "success_url": success_url,
            "cancel_url": cancel_url,
            "line_items[0][price_data][currency]": "usd",
            "line_items[0][price_data][product_data][name]": f"SignalForge {plan_id.title()} Plan",
            "line_items[0][price_data][unit_amount]": str(int(amount_cents)),
            "line_items[0][quantity]": "1",
            "metadata[tenant_id]": tenant_id,
            "metadata[invoice_id]": invoice_id,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.api_base}/v1/checkout/sessions",
            data=form,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.secret_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "mode": "live", "session_id": data.get("id"), "checkout_url": data.get("url"), "raw": data}


def reconcile_stripe_webhook(
    db_path: Path,
    raw_body: bytes,
    sig_header: str,
    webhook_secret: str,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Strictly verify Stripe webhook signature & replay window, then mark matching ledger invoice paid."""
    if not verify_stripe_signature_strict(raw_body, sig_header, webhook_secret, now_ts=now_ts):
        raise PermissionError("stripe_webhook_signature_or_timestamp_invalid")
    event = json.loads(raw_body.decode("utf-8"))
    etype = str(event.get("type") or "")
    obj = (event.get("data") or {}).get("object") or {}
    meta = obj.get("metadata") or {}
    invoice_id = str(meta.get("invoice_id") or obj.get("invoice_id") or "").strip()
    pay_ref = str(obj.get("payment_intent") or obj.get("id") or event.get("id") or "stripe_evt").strip()

    if etype in ("checkout.session.completed", "invoice.paid") and invoice_id:
        paid = mark_invoice_paid(db_path, invoice_id, payment_ref=pay_ref)
        return {"ok": True, "reconciled": True, "event_type": etype, "invoice": paid}
    return {"ok": True, "reconciled": False, "event_type": etype}
