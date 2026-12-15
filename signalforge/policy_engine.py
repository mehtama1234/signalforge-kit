"""signalforge.policy_engine — Deterministic Compliance Policy-as-Code Engine (Zero-Dep OPA-Style Evaluator)."""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List

POLICY_PRESETS: Dict[str, Dict[str, Any]] = {
    "fda-524b-strict": {
        "policy_id": "fda-524b-strict",
        "version": "1.0.0",
        "description": "Strict FDA 524B & 21 CFR Part 11 medical device release gate.",
        "rules": [
            {"id": "no-critical-cves", "field": "critical_cves", "op": "lte", "value": 0, "severity": "CRITICAL"},
            {"id": "no-cisa-kev", "field": "cisa_kev_hits", "op": "lte", "value": 0, "severity": "CRITICAL"},
            {"id": "four-eyes-quorum", "field": "approvers_count", "op": "gte", "value": 2, "severity": "HIGH"},
            {"id": "hash-chain-valid", "field": "audit_chain_valid", "op": "eq", "value": True, "severity": "CRITICAL"},
            {"id": "min-readiness", "field": "readiness_score_100", "op": "gte", "value": 90, "severity": "HIGH"},
        ],
    },
    "eu-gdpr-ai-act": {
        "policy_id": "eu-gdpr-ai-act",
        "version": "1.0.0",
        "description": "EU GDPR Art. 44 data sovereignty + EU AI Act high-risk governance gate.",
        "rules": [
            {"id": "eu-region-pin", "field": "region", "op": "in", "value": ["eu-central-1", "eu-west-1"], "severity": "CRITICAL"},
            {"id": "no-cross-border-export", "field": "cross_border_export", "op": "eq", "value": False, "severity": "CRITICAL"},
            {"id": "pii-scrub-enabled", "field": "pii_scrub_enabled", "op": "eq", "value": True, "severity": "CRITICAL"},
            {"id": "agent-cost-cap", "field": "agent_cost_cents", "op": "lte", "value": 500, "severity": "HIGH"},
            {"id": "hitl-enabled", "field": "hitl_oversight", "op": "eq", "value": True, "severity": "HIGH"},
        ],
    },
    "fintech-dora-soc2": {
        "policy_id": "fintech-dora-soc2",
        "version": "1.0.0",
        "description": "EU DORA + SOC 2 Type II operational resilience gate.",
        "rules": [
            {"id": "zero-open-sev1", "field": "open_sev1_incidents", "op": "lte", "value": 0, "severity": "CRITICAL"},
            {"id": "zero-dlq", "field": "outbox_dead_letter", "op": "lte", "value": 0, "severity": "HIGH"},
            {"id": "key-rotation-active", "field": "active_jwt_kid_present", "op": "eq", "value": True, "severity": "CRITICAL"},
            {"id": "backup-verified", "field": "backup_verified", "op": "eq", "value": True, "severity": "HIGH"},
        ],
    },
}


def _eval_rule(actual: Any, op: str, expected: Any) -> bool:
    if actual is None:
        return False
    if op == "eq":
        return actual == expected
    if op == "neq":
        return actual != expected
    if op == "lte":
        return float(actual) <= float(expected)
    if op == "gte":
        return float(actual) >= float(expected)
    if op == "lt":
        return float(actual) < float(expected)
    if op == "gt":
        return float(actual) > float(expected)
    if op == "in":
        return actual in (expected if isinstance(expected, list) else [])
    if op == "not_in":
        return actual not in (expected if isinstance(expected, list) else [])
    raise ValueError(f"unsupported_policy_op: {op}")


def list_policy_presets() -> Dict[str, Any]:
    items = [POLICY_PRESETS[k] for k in sorted(POLICY_PRESETS.keys())]
    out = {"ok": True, "schema": "signalforge.policy_presets.v1", "presets_count": len(items), "presets": items}
    out["presets_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()
    return out


def evaluate_policy(policy: Dict[str, Any], workload: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically evaluate a Policy-as-Code rule bundle against a workload dict (fail-closed on missing fields)."""
    rules = policy.get("rules") or []
    results: List[Dict[str, Any]] = []
    violations: List[Dict[str, Any]] = []

    for rule in rules:
        rid = str(rule.get("id") or "unnamed_rule")
        field = str(rule.get("field") or "")
        op = str(rule.get("op") or "eq")
        expected = rule.get("value")
        severity = str(rule.get("severity") or "HIGH").upper()
        actual = workload.get(field)
        try:
            passed = _eval_rule(actual, op, expected)
        except Exception:
            passed = False
        entry = {
            "rule_id": rid,
            "field": field,
            "op": op,
            "expected": expected,
            "actual": actual,
            "severity": severity,
            "passed": passed,
        }
        results.append(entry)
        if not passed:
            violations.append(entry)

    allowed = len(violations) == 0
    decision: Dict[str, Any] = {
        "ok": True,
        "schema": "signalforge.policy_decision.v1",
        "evaluated_at_epoch": round(time.time(), 3),
        "policy_id": str(policy.get("policy_id") or "custom-policy"),
        "policy_version": str(policy.get("version") or "1.0.0"),
        "allowed": allowed,
        "verdict": "ALLOW" if allowed else "DENY",
        "rules_passed": len(results) - len(violations),
        "rules_total": len(results),
        "violations_count": len(violations),
        "violations": violations,
        "rule_results": results,
    }
    decision["policy_decision_sha256"] = hashlib.sha256(json.dumps(decision, sort_keys=True).encode("utf-8")).hexdigest()
    return decision
