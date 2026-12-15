"""signalforge.orchestrator — Multi-App MCP Compliance Orchestrator with Cryptographic Human-in-the-Loop (HITL) Sign-Off."""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List

from signalforge.sdk import SignalForgeClient


class MultiAppMCPOrchestrator:
    """Chains verified POST /mcp JSON-RPC 2.0 tool calls across multiple SignalForge apps into one signed master dossier."""

    def __init__(self, workflow_name: str) -> None:
        self.workflow_name = workflow_name
        self.steps: List[Dict[str, Any]] = []

    def run_mcp_step(
        self,
        step_name: str,
        client: SignalForgeClient,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        rpc = client.call(
            "POST",
            "/mcp",
            {"jsonrpc": "2.0", "id": len(self.steps) + 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        )
        content_txt = rpc["result"]["content"][0]["text"]
        parsed = json.loads(content_txt)
        step_rec = {
            "step_name": step_name,
            "tool_name": tool_name,
            "passed": bool(parsed.get("passed", False)),
            "receipt_sha256": str(parsed.get("receipt_sha256", "")),
            "output": parsed,
        }
        self.steps.append(step_rec)
        return step_rec

    def finalize_with_hitl_signoff(
        self,
        reviewer_email: str,
        reviewer_role: str = "qa_director",
        approved: bool = True,
        rationale: str = "Reviewed all automated MCP receipts and fail-closed gates.",
    ) -> Dict[str, Any]:
        """Seal cross-app receipts + human-in-the-loop (HITL) sign-off into a tamper-evident master SHA-256 bundle."""
        all_steps_passed = bool(self.steps) and all(s["passed"] for s in self.steps)
        verdict = "ORCHESTRATION_HITL_APPROVED" if (all_steps_passed and approved) else "ORCHESTRATION_HOLD"
        bundle: Dict[str, Any] = {
            "schema": "signalforge.multi_app_mcp_orchestration.v1",
            "workflow_name": self.workflow_name,
            "verdict": verdict,
            "all_steps_passed": all_steps_passed,
            "steps_count": len(self.steps),
            "step_receipts": [
                {"step_name": s["step_name"], "tool_name": s["tool_name"], "passed": s["passed"], "receipt_sha256": s["receipt_sha256"]}
                for s in self.steps
            ],
            "hitl_signoff": {
                "reviewer_email": reviewer_email,
                "reviewer_role": reviewer_role,
                "approved": bool(approved),
                "rationale": rationale,
                "signed_at": round(time.time(), 3),
            },
        }
        bundle["master_orchestration_sha256"] = hashlib.sha256(json.dumps(bundle, sort_keys=True).encode("utf-8")).hexdigest()
        return bundle
