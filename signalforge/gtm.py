"""signalforge.gtm — Repeatable Signal Desk Landing Page, 12-Slide Investor Pitch Deck & Technical White Paper Generator.

Zero third-party dependencies. Generates publication-grade Signal Desk HTML assets for any SignalForge SaaS startup.
"""
from __future__ import annotations

import html
from typing import Dict


def _esc(val: str) -> str:
    return html.escape(str(val or ""), quote=True)


def build_landing_html(
    slug: str,
    name: str,
    template: str,
    pain_point: str,
    buyer: str,
    pass_floor_pct: float,
    pro_usd: int,
    ent_usd: int,
    charter_note: str,
) -> str:
    s_name, s_slug, s_tpl = _esc(name), _esc(slug), _esc(template.title())
    s_pain, s_buyer, s_charter = _esc(pain_point), _esc(buyer), _esc(charter_note)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s_name} — Signal Desk Landing Page</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
</head>
<body>
  <div class="sf-wrap">
    <div class="sf-hero">
      <div class="sf-eyebrow">SignalForge Production SaaS · {s_tpl} Vertical · {s_slug}</div>
      <h1>{s_name}</h1>
      <p class="sf-lead">{s_pain}</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;">
        <a class="sf-btn sf-btn-primary" href="/">Launch Live App &rarr;</a>
        <a class="sf-btn" href="/deck">12-Slide Investor Deck</a>
        <a class="sf-btn" href="/whitepaper">Technical White Paper</a>
        <a class="sf-btn" href="/portal">Developer Console</a>
        <a class="sf-btn" href="/docs">OpenAPI 3.1 Docs</a>
      </div>
    </div>

    <div class="sf-kpi-bar">
      <div class="sf-kpi"><div class="sf-kpi-lbl">Fail-Closed Gate Floor</div><div class="sf-kpi-val">{pass_floor_pct:.0f}%</div></div>
      <div class="sf-kpi"><div class="sf-kpi-lbl">Audit Standard</div><div class="sf-kpi-val">SHA-256</div></div>
      <div class="sf-kpi"><div class="sf-kpi-lbl">Evidence Exports</div><div class="sf-kpi-val">PDF + ZIP</div></div>
      <div class="sf-kpi"><div class="sf-kpi-lbl">Agent Interop</div><div class="sf-kpi-val">Auto-MCP</div></div>
    </div>

    <div class="sf-grid">
      <div class="sf-card">
        <h3>1. Built for {s_buyer}</h3>
        <p style="color:var(--sf-muted);font-size:14px;">Replace fragile spreadsheets with a deterministic, fail-closed verification workbench. Upload real domain CSV artifacts, receive instant pass/hold verdicts, and archive tamper-evident 21 CFR Part 11 SHA-256 receipts.</p>
      </div>
      <div class="sf-card">
        <h3>2. Enterprise Security &amp; Scale</h3>
        <p style="color:var(--sf-muted);font-size:14px;">Salted PBKDF2-HMAC-SHA256 user accounts, HS256 JWTs, scoped SHA-256 <code>X-API-Key</code> auth with instant revocation, SQLite WAL locally with PostgreSQL Row-Level Security (RLS) migration for multi-replica cloud scale.</p>
      </div>
      <div class="sf-card">
        <h3>3. Developer &amp; Agent Native</h3>
        <p style="color:var(--sf-muted);font-size:14px;">Ships with zero-dependency Python &amp; ESM JS/TS SDKs, OpenAPI 3.1 explorer, HMAC-SHA256 signed webhooks, Prometheus <code>/metrics</code>, and native Model Context Protocol (<code>POST /mcp</code>) tool execution.</p>
      </div>
    </div>

    <div class="sf-grid">
      <div class="sf-card">
        <div class="sf-eyebrow">Pro Plan</div>
        <h2>${int(pro_usd):,} <span style="font-size:14px;color:var(--sf-muted);">/ month</span></h2>
        <p style="color:var(--sf-muted);font-size:13.5px;">10 seats · Unlimited CSV uploads, branded PDF 1.4 reports, SHA-256 ZIP dossiers, scoped API keys &amp; signed webhooks.</p>
        <a class="sf-btn sf-btn-primary" href="/">Start Pro Workspace</a>
      </div>
      <div class="sf-card">
        <div class="sf-eyebrow">Enterprise Plan</div>
        <h2>${int(ent_usd):,} <span style="font-size:14px;color:var(--sf-muted);">/ month</span></h2>
        <p style="color:var(--sf-muted);font-size:13.5px;">50 seats · Dedicated PostgreSQL RLS, 21 CFR Part 11 audit ledger, Auto-MCP agent integration &amp; non-root container deploy.</p>
        <a class="sf-btn" href="/portal">Open Enterprise Console</a>
      </div>
    </div>

    <div class="sf-notice"><strong>Truth-in-Evidence Charter:</strong> {s_charter}</div>
  </div>
</body>
</html>
"""


def build_deck_html(
    slug: str,
    name: str,
    template: str,
    pain_point: str,
    buyer: str,
    pass_floor_pct: float,
    pro_usd: int,
    ent_usd: int,
    charter_note: str,
) -> str:
    s_name, s_slug, s_tpl = _esc(name), _esc(slug), _esc(template.title())
    s_pain, s_buyer, s_charter = _esc(pain_point), _esc(buyer), _esc(charter_note)
    arr_base = (10 * int(pro_usd) + 3 * int(ent_usd)) * 12
    slides = [
        ("01 / Cover", s_name, f"Production-Ready Modular {s_tpl} SaaS built on SignalForge Kit (`{s_slug}`)."),
        ("02 / The Pain Point", "An Unsolved Operational Bottleneck", s_pain),
        ("03 / Why Now", "2026 Regulatory & Market Inflection", "Regulated teams face stricter audit trails (21 CFR Part 11, ISO 13485, FDA MDR, payer VBCs) while still relying on error-prone spreadsheets."),
        ("04 / Product Solution", "Signal Desk Verification Workbench", f"Upload real domain CSV artifacts, enforce a deterministic {pass_floor_pct:.0f}% fail-closed gate, and export branded PDF 1.4 + SHA-256 signed ZIP dossiers in one click."),
        ("05 / Cryptographic Trust", "21 CFR Part 11 Audit Ledger", "Every run computes a canonical SHA-256 receipt stored in tenant-isolated SQLite WAL / PostgreSQL RLS and verifiable on demand via GET /api/runs/{id}/verify."),
        ("06 / Security & Multi-Tenancy", "Zero-Dependency Enterprise Core", "Salted 120k-iter PBKDF2-HMAC-SHA256 user accounts, HS256 JWTs, scoped SHA-256 X-API-Key authentication with instant revocation, and HMAC-SHA256 signed webhooks."),
        ("07 / Developer & AI Agent Stack", "Auto-MCP + Dual Python & TS SDKs", "Every endpoint auto-publishes to OpenAPI 3.1 (/docs), Model Context Protocol (POST /mcp + stdio), and zero-dep Python & ESM JS/TS client SDKs."),
        ("08 / Target Buyer & GTM", f"Built for {s_buyer}", "Land with self-serve Pro workspaces ($" + f"{int(pro_usd):,}/mo) and expand to multi-site Enterprise deployments ($" + f"{int(ent_usd):,}/mo) via signed compliance dossiers."),
        ("09 / Unit Economics", f"Illustrative ARR Path: ${arr_base:,}/yr (13 Accounts)", f"10 Pro accounts (${int(pro_usd):,}/mo) + 3 Enterprise accounts (${int(ent_usd):,}/mo) = ${arr_base:,}/yr simulated ARR with >84% SaaS gross margin."),
        ("10 / Modular Scalability", "Cloud-Native Single Container to K8s", "Non-root Docker (UID 10001), 1-click Render/Fly blueprints, Prometheus /metrics, and PostgreSQL RLS migration SQL included out-of-the-box."),
        ("11 / Verification Proof", "Automated 10/10 Gate Certification", "Verified via `signalforge verify`: auth, API key lifecycle, pass & fail-closed CSV gates, receipt integrity, PDF 1.4, ZIP SHA-256 manifest, MCP, webhooks & deploy preflight."),
        ("12 / Charter & Next Steps", "Truth-in-Evidence & Deployment", s_charter),
    ]
    slide_cards = "\n".join(
        f"""<section class="sf-card slide" data-slide="{i + 1}">
          <div class="sf-eyebrow">Slide {i + 1} of 12 · {kicker}</div>
          <h2 style="font-size:28px;margin-top:8px;">{title}</h2>
          <p style="font-size:16px;color:var(--sf-muted);max-width:780px;margin-top:12px;">{body}</p>
        </section>"""
        for i, (kicker, title, body) in enumerate(slides)
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s_name} — 12-Slide Investor Pitch Deck</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
  <style>
    .slide {{ min-height: 300px; display: none; padding: 34px; margin-bottom: 18px; }}
    .slide.active {{ display: block; }}
    @media print {{ .slide {{ display: block !important; page-break-after: always; }} .deck-nav {{ display: none; }} }}
  </style>
</head>
<body>
  <div class="sf-wrap">
    <div class="sf-hero deck-nav" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
      <div>
        <div class="sf-eyebrow">12-Slide Investor Pitch Deck · {s_slug}</div>
        <h1 style="font-size:26px;">{s_name}</h1>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <button class="sf-btn" onclick="step(-1)">&larr; Prev</button>
        <span class="sf-pill sf-pill-accent" id="counter">1 / 12</span>
        <button class="sf-btn sf-btn-primary" onclick="step(1)">Next &rarr;</button>
        <button class="sf-btn" onclick="window.print()">Print / Save PDF</button>
        <a class="sf-btn" href="/landing">Landing</a>
        <a class="sf-btn" href="/">Live App</a>
      </div>
    </div>
    {slide_cards}
  </div>
  <script>
    const slides = Array.from(document.querySelectorAll(".slide"));
    let idx = 0;
    function show(n) {{
      idx = (n + slides.length) % slides.length;
      slides.forEach((s, i) => s.classList.toggle("active", i === idx));
      document.getElementById("counter").textContent = (idx + 1) + " / " + slides.length;
    }}
    function step(d) {{ show(idx + d); }}
    document.addEventListener("keydown", e => {{ if (e.key === "ArrowRight") step(1); if (e.key === "ArrowLeft") step(-1); }});
    show(0);
  </script>
</body>
</html>
"""


def build_whitepaper_html(
    slug: str,
    name: str,
    template: str,
    pain_point: str,
    buyer: str,
    pass_floor_pct: float,
    charter_note: str,
) -> str:
    s_name, s_slug, s_tpl = _esc(name), _esc(slug), _esc(template.title())
    s_pain, s_buyer, s_charter = _esc(pain_point), _esc(buyer), _esc(charter_note)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s_name} — Technical White Paper</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
</head>
<body>
  <div class="sf-wrap" style="max-width:880px;">
    <div class="sf-hero">
      <div class="sf-eyebrow">Technical White Paper &amp; Architecture Specification · {s_slug}</div>
      <h1>{s_name}: Deterministic Fail-Closed Verification &amp; Cryptographic Evidence Architecture</h1>
      <p class="sf-lead">Vertical: {s_tpl} · Target Stakeholders: {s_buyer}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="sf-btn sf-btn-primary" href="/">Open Live App</a>
        <a class="sf-btn" href="/landing">Landing Page</a>
        <a class="sf-btn" href="/deck">12-Slide Deck</a>
        <button class="sf-btn" onclick="window.print()">Print / Save PDF</button>
      </div>
    </div>

    <div class="sf-card" style="margin-bottom:16px;">
      <h2>1. Abstract &amp; Industry Problem</h2>
      <p>{s_pain}</p>
      <p>{s_name} addresses this gap with a zero-dependency, tenant-isolated SaaS verification workbench engineered on <strong>SignalForge Kit</strong>, delivering deterministic pass/fail gating ({pass_floor_pct:.0f}% release floor), cryptographic 21 CFR Part 11 SHA-256 receipts, and automated PDF 1.4 / signed ZIP evidence packaging.</p>
    </div>

    <div class="sf-card" style="margin-bottom:16px;">
      <h2>2. Modular System Architecture</h2>
      <ul>
        <li><strong>Identity &amp; Access Control:</strong> Salted 120,000-iteration PBKDF2-HMAC-SHA256 user accounts, HS256 JWT sessions, and SHA-256 hashed programmatic API keys (<code>X-API-Key</code>) with instant revocation.</li>
        <li><strong>Multi-Tenant Persistence:</strong> SQLite WAL for single-node local/edge deployments with idempotent PostgreSQL Row-Level Security (RLS) migration SQL for multi-replica horizontal cloud scale.</li>
        <li><strong>Fail-Closed Evidence Pipeline:</strong> Real CSV artifact ingestion computes deterministic pass rates against the {pass_floor_pct:.0f}% threshold, seals a canonical SHA-256 receipt in the audit ledger, and renders branded PDF 1.4 reports plus tamper-evident ZIP dossiers (<code>MANIFEST_SHA256.json</code>).</li>
        <li><strong>AI Agent &amp; Developer Interop:</strong> Native Model Context Protocol (<code>POST /mcp</code> + stdio), OpenAPI 3.1 explorer (<code>/docs</code>), Prometheus telemetry (<code>/metrics</code>), HMAC-SHA256 outbound webhooks, and dual zero-dep Python &amp; ESM JS/TS SDKs.</li>
      </ul>
    </div>

    <div class="sf-card" style="margin-bottom:16px;">
      <h2>3. Verification &amp; Cloud Deployment Readiness</h2>
      <p>Every release passes 10 automated end-to-end verification gates via <code>signalforge verify</code> and cloud preflight via <code>signalforge deploy --check</code> (non-root UID 10001 Dockerfile, Render blueprint, secret hygiene, and database backend detection).</p>
    </div>

    <div class="sf-notice"><strong>Truth-in-Evidence Charter:</strong> {s_charter}</div>
  </div>
</body>
</html>
"""


def build_gtm_bundle(
    slug: str,
    name: str,
    template: str = "compliance",
    pain_point: str = "",
    buyer: str = "Enterprise Engineering & QA/RA Teams",
    pass_floor_pct: float = 85.0,
    pro_usd: int = 499,
    ent_usd: int = 1999,
    charter_note: str = "",
) -> Dict[str, str]:
    """Return {landing.html, deck.html, whitepaper.html} for any SignalForge SaaS startup."""
    pp = pain_point.strip() or f"Regulated {template} teams lose weeks to manual spreadsheet audits and lack tamper-evident verification dossiers."
    ch = charter_note.strip() or f"{name} runs deterministic in-silico {template} verification; formal domain review remains required."
    return {
        "landing.html": build_landing_html(slug, name, template, pp, buyer, pass_floor_pct, pro_usd, ent_usd, ch),
        "deck.html": build_deck_html(slug, name, template, pp, buyer, pass_floor_pct, pro_usd, ent_usd, ch),
        "whitepaper.html": build_whitepaper_html(slug, name, template, pp, buyer, pass_floor_pct, ch),
    }
