# SignalForge Kit (`v2.2.0`)

**One zero-dependency safety and audit engine underneath, five ready-to-run products on top.**

SignalForge Kit checks uploaded files against strict rules in ~30 ms, seals every run into a SHA-256 hash-chained logbook, blocks release until two different named specialists stamp approval, and exports printable `%PDF-1.4` packets, JUnit XML, and raw JSON/CSV chains — with **zero external Python runtime packages**.

**Live 12-Page Interactive Studio:** [https://mehtama1234.github.io/signalforge-kit/](https://mehtama1234.github.io/signalforge-kit/)

---

## Five Turnkey Vertical Products (`examples/`)

| Product | Folder | What It Stops |
|---|---|---|
| **RoboSafe Gate** | `examples/robosafe-gate` | Unsafe robot firmware pushing past `150 N` or stopping slower than `50 ms` |
| **FinAudit Desk** | `examples/finaudit-desk` | Quarter-end close with even a `$0.01` bank-vs-books gap or duplicate wire |
| **IoT Telemetry QC** | `examples/iot-telemetry-qc` | Drifting room/cold-chain sensors spoiling daily reports |
| **MedReg Check** | `examples/medreg-check` | Wearable patches exceeding `41.0 °C`, `10 µA` stray current, or dropping signals |
| **BioTrial Vault** | `examples/biotrial-vault` | Raw patient names, birth dates, emails, or SSNs ever leaving the clinic |

---

## 10-Second Local Quickstart (Zero External Packages)

```bash
# 1. Verify any starter app
python -m signalforge verify examples/robosafe-gate/app.py

# 2. Run the fail-closed CI gate (Exit 0 = pass, Exit 2 = hard stop)
python -m signalforge gate --vertical robosafe --input wrist_test.csv --junit out.xml --pdf cert.pdf

# 3. Run the 8-pillar production health check
python -m signalforge doctor ./.tmp_data --min-score 95

# 4. Launch a local server + 12-page SignalForge Studio
python -m signalforge dev examples/biotrial-vault/app.py --port 8080
```

## Live Production Stack (Docker Compose + PostgreSQL 16 RLS)

Run the full production stack with `postgres:16-alpine` (`FORCE ROW LEVEL SECURITY` across all 12 tables, non-superuser `sf_app_user`), Gunicorn 4×4 app, `/studio-app/` mounted, and Caddy TLS:

```bash
docker compose \
  -f deploy/production-wsgi/docker-compose.prod.yml \
  -f deploy/production-wsgi/docker-compose.local.yml \
  --env-file deploy/production-wsgi/.env.production up -d --build
```

Verify live readiness:

```bash
curl -s http://127.0.0.1:8080/readyz
# {"status":"ready","db":"ok","backend":"postgresql_rls","tables":12,"rls_tables":12,...}
```

---

## SignalForge Studio (`frontend/` → `docs/studio-app/`)

Built on `@mehtama1234/signal-desk-ui` with bundled OFL fonts, Paper Light and native Warm Dark (`research-dark`) themes, `⌘K` Command Palette, 4-Step Guided Tour (`t`), and **6 printable plain-English pitch decks** (`p`):

- `#showcase` — Platform Cutaway, `SankeyFlow`, `Dumbbell`, `Waterfall`, Savings Calculator, `TwoClocks`, Scorecard, `TwoByTwo`, `CheckGrid`, `SlopeChart`, `CalendarHeat`, and 4 Auditor Q&A Proofs
- `#robosafe`, `#finaudit`, `#iot`, `#medreg`, `#biotrial` — Bespoke interactive instruments, Live PDF Certificate Preview, Two-Person Sign-Off, and Visual Hash-Chain Tamper Simulator
- `#toolchain` — Interactive CLI & Python SDK Exit 0/2 Command Builder
- `#sandbox` — Live browser-local CSV editor with instant row-by-row `UnitSquares` verdict & JUnit/PDF/JSON export
- `#security` — Interactive Postgres 16 RLS 403 Wall Simulator & 6-control Audit Matrix
- `#pricing` — Transparent tiers (`$0` Open Core · `$1,800/mo` 21-Day Pilot · `$4,500/mo` Full Platform) + downloadable PDF Scope Builder
- `#whitepaper` — Empirical Latency & Supply-Chain `BarChart`s + 5-Track Audit Cutaway + Monograph PDF
- `#ops` — 8-Week `SparkTable` + Live `HMAC-SHA256` Webhook Simulator

---

## Empirical Verification (`18 / 18` Canonical Suites)

Full reproducible commands, before/after latency (`p50 = 29.5 ms`), mutation kill (`7/7`), and live Postgres 16 RLS proofs are published in [`docs/PRODUCTION_AUDIT_REPORT.md`](docs/PRODUCTION_AUDIT_REPORT.md).
