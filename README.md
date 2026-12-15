# SignalForge Kit

Zero-dependency, modular, plug-and-play regulated SaaS framework with **Signal Desk UI**, **PBKDF2/JWT/X-API-Key Auth**, **21 CFR Part 11 SHA-256 Audit Ledger**, **PDF 1.4 & Signed ZIP Dossiers**, **Auto-MCP (`POST /mcp` + stdio)**, **Visual App Studio (`/studio`)**, **Enterprise Developer Console (`/portal`)**, **Python & ESM JS/TS SDKs**, and **Cloud Deploy Preflight**.

## Quickstart
```bash
python -m signalforge init my-saas --name "My SaaS" --template finance --out ./apps
python -m signalforge verify ./apps/my-saas/app.py
python -m signalforge deploy --check ./apps/my-saas
python -m signalforge dev ./apps/my-saas/app.py --port 8400
```

## Included Turnkey Starters (`examples/`)
- `examples/finaudit-desk` — Finance & Claims Verification SaaS
- `examples/medreg-check` — Regulatory Compliance SaaS
- `examples/iot-telemetry-qc` — Hardware & Sensor Telemetry QC SaaS
