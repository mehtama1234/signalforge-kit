# SignalForge Kit — Production Launch & Package Publish Checklist (`v2.1.0`)

## 1. Publish to PyPI (`pip install signalforge-kit`)
1. Go to https://pypi.org/manage/account/publishing/ and add a **Trusted Publisher**:
   - Owner: `mehtama1234` · Repo: `signalforge-kit` · Workflow: `release.yml`
2. In GitHub repo **Settings → Secrets and variables → Actions → Variables**, set `ENABLE_PYPI_PUBLISH = true`.
3. Push any `v*` tag (e.g. `git tag v2.1.0 && git push origin --tags`) — `.github/workflows/release.yml` automatically builds the wheel/sdist, attaches the CycloneDX 1.5 SBOM, and publishes to PyPI!

## 2. Publish to npm (`npm install @signalforge/kit`)
1. Add your `NPM_TOKEN` secret in GitHub repo **Settings → Secrets and variables → Actions**.
2. Set Actions Variable `ENABLE_NPM_PUBLISH = true`.

## 3. Deploy Any of the 5 Startups Live in Under 2 Minutes
### Option A: Fly.io (`fly.toml` included in every starter)
```bash
cd examples/robosafe-gate
fly launch --copy-config --no-deploy
fly secrets set JWT_SECRET="$(openssl rand -hex 32)"
fly deploy
```
### Option B: Render (`render.yaml` Blueprint)
Connect this repository in Render → **New Blueprint Instance** → select `examples/<slug>/render.yaml`.

### Option C: Railway (`railway.json`)
```bash
cd examples/finaudit-desk
railway init && railway up
```
### Option D: Self-Hosted Gunicorn + PostgreSQL 16 RLS + Caddy 2 HTTPS
```bash
cd deploy/production-wsgi
cp .env.production.example .env
docker compose -f docker-compose.prod.yml up -d
```
