"""signalforge.entitlements — Plan-Tier Quotas, Entitlement Matrix & Strict Role-Based Access Control (RBAC)."""
from __future__ import annotations

from typing import Any, Dict, Set

TIER_LIMITS: Dict[str, Dict[str, int]] = {
    "free": {"max_api_keys": 1, "max_webhooks": 1, "max_runs_monthly": 25, "max_seats": 2},
    "pro": {"max_api_keys": 10, "max_webhooks": 10, "max_runs_monthly": 1000, "max_seats": 10},
    "enterprise": {"max_api_keys": 100, "max_webhooks": 50, "max_runs_monthly": 100000, "max_seats": 100},
}

ADMIN_ROLES: Set[str] = {"founder", "admin"}
WRITE_ROLES: Set[str] = {"founder", "admin", "qa_reviewer", "clinician"}


def resolve_effective_tier(subscription: Dict[str, Any], claim_tier: str = "free") -> str:
    """Resolve effective plan tier from active Stripe subscription, falling back to token claim."""
    if subscription.get("status") == "active":
        pid = str(subscription.get("plan_id") or "").lower()
        if "ent" in pid:
            return "enterprise"
        if "pro" in pid or "fund" in pid or "lab" in pid or "coe" in pid:
            return "pro"
    ct = str(claim_tier or "free").lower()
    return ct if ct in TIER_LIMITS else "free"


def check_entitlements(tier: str, active_keys: int, active_webhooks: int, total_runs: int) -> Dict[str, Any]:
    limits = TIER_LIMITS.get(tier, TIER_LIMITS["free"])
    return {
        "tier": tier,
        "limits": limits,
        "usage": {"active_api_keys": active_keys, "active_webhooks": active_webhooks, "total_runs": total_runs},
        "can_create_api_key": active_keys < limits["max_api_keys"],
        "can_create_webhook": active_webhooks < limits["max_webhooks"],
        "can_execute_run": total_runs < limits["max_runs_monthly"],
    }


def is_admin_role(role: str) -> bool:
    return str(role or "").lower() in ADMIN_ROLES
