# Public Launch Post & 60-Second Cloud / PyPI Publish Guide

## 1. Plain-English Launch Post (Hacker News / LinkedIn / GitHub Discussions)

**Title:** Show HN: SignalForge Kit v2.2 — One zero-dependency Python engine powering 5 regulated safety & audit tools

> High-stakes teams — factory robotics, accounting close, cold-room sensors, medical wearables, and clinical studies — still check safety limits and audit files in fragile spreadsheets and approve releases in chat threads.
>
> We built **SignalForge Kit** (`v2.2.0`): a 46-module Python 3.11+ engine with **zero external runtime packages** that checks uploaded CSVs in ~30 ms (`p50 = 29.5 ms` under a 100-request burst), seals every run into a SHA-256 hash-chained logbook, enforces server-side two-person sign-off (`HTTP 403` on self-approval), and exports `%PDF-1.4` packets, JUnit XML, and raw JSON/CSV chains.
>
> - **Interactive 12-page Studio (no login required):** https://mehtama1234.github.io/signalforge-kit/
> - **Try breaking a rule live:** Open `#robosafe` (click `Test Collision Spike 184 N`), `#sandbox` (edit any CSV row live), or `#security` (test the Postgres 16 `FORCE ROW LEVEL SECURITY` 403 wall).
> - **Source & 18 verified test suites:** https://github.com/mehtama1234/signalforge-kit
>
> Everything runs locally on Python stdlib alone or deploys with Docker Compose + Postgres 16 RLS (`12/12` tables isolated under a non-superuser role). Would love feedback from anyone building CI safety gates or audit pipelines!

---

## 2. Deploy Live Public Backend in 60 Seconds (Fly.io or Railway)

### Option A — Fly.io (uses existing `fly.toml` + `Dockerfile.prod`)
```bash
fly auth login
fly launch --copy-config --no-deploy
fly postgres create --name signalforge-pg16
fly postgres attach signalforge-pg16
fly secrets set JWT_SECRET="$(openssl rand -hex 32)"
fly deploy
curl -s https://<your-app>.fly.dev/readyz
```

### Option B — Railway (uses existing `railway.json` + `Dockerfile.prod`)
```bash
railway login
railway init
railway add --database postgres
railway variables set JWT_SECRET="$(openssl rand -hex 32)"
railway up
```

---

## 3. Enable Automated PyPI & npm Publishing

`.github/workflows/release.yml` is already wired for PyPI Trusted Publishing (`pypa/gh-action-pypi-publish`) and npm:

1. On **PyPI**, add a Trusted Publisher for `mehtama1234/signalforge-kit` → workflow `release.yml` → environment `pypi`.
2. In GitHub **Settings → Secrets and variables → Actions → Variables**, set `ENABLE_PYPI_PUBLISH = true` (and `ENABLE_NPM_PUBLISH = true` with `NPM_TOKEN` secret for `@signalforge/client`).
3. Every future `git tag v2.x.y && git push origin v2.x.y` automatically publishes the wheel, sdist, CycloneDX 1.5 SBOM, GitHub Release, PyPI package, and npm SDK.
