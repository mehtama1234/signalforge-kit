"""signalforge.mcp — Zero-Dependency Auto-MCP (Model Context Protocol JSON-RPC 2.0) Server for Any SignalForge SaaSApp."""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional, Tuple

from signalforge.core import TenantStore


def build_mcp_tools_list(app: Any) -> List[Dict[str, Any]]:
    """Auto-discover all registered @app.route endpoints and expose them as MCP tool definitions."""
    tools: List[Dict[str, Any]] = [
        {
            "name": f"{app.slug.replace('-', '_')}_run_history",
            "description": f"List chronological tenant audit run history for {app.name}.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        }
    ]
    for (method, path), meta in app._routes.items():
        tool_name = f"{app.slug.replace('-', '_')}_{path.strip('/').replace('/', '_').replace('-', '_')}"
        tools.append(
            {
                "name": tool_name,
                "description": f"[{method} {path}] {meta.get('summary') or app.name}",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": True},
                "_route": (method, path),
            }
        )
    return tools


def handle_mcp_jsonrpc(
    app: Any,
    rpc_req: Dict[str, Any],
    claims: Dict[str, Any],
    store: TenantStore,
) -> Tuple[int, Dict[str, Any]]:
    """Handle a single MCP JSON-RPC 2.0 request (initialize, tools/list, tools/call)."""
    req_id = rpc_req.get("id")
    method = str(rpc_req.get("method") or "")
    params = rpc_req.get("params") or {}

    if method == "initialize":
        return 200, {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": f"signalforge-{app.slug}", "version": app.version},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        public_tools = [
            {"name": t["name"], "description": t["description"], "inputSchema": t["inputSchema"]}
            for t in build_mcp_tools_list(app)
        ]
        return 200, {"jsonrpc": "2.0", "id": req_id, "result": {"tools": public_tools}}

    if method == "tools/call":
        tname = str(params.get("name") or "")
        args = params.get("arguments") or {}
        if tname == f"{app.slug.replace('-', '_')}_run_history":
            runs = store.list_runs(str(claims["tenant_id"]))
            return 200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps({"ok": True, "count": len(runs), "runs": runs}, indent=2)}]},
            }
        for t in build_mcp_tools_list(app):
            if t["name"] == tname and "_route" in t:
                rm, rp = t["_route"]
                handler = app._routes[(rm, rp)]["handler"]
                st, data = handler(args, claims, store)
                return 200, {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": st >= 400,
                        "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    },
                }
        return 200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}

    return 200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported MCP method: {method}"}}


def serve_mcp_stdio(app: Any, store: TenantStore, tenant_id: str = "mcp_local", actor: str = "agent@signalforge.example.com") -> None:
    """Run line-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    claims = {"tenant_id": tenant_id, "sub": actor, "role": "founder", "tier": "pro"}
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            _st, resp = handle_mcp_jsonrpc(app, req, claims, store)
        except Exception as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
