"""signalforge.gtm — Sense-to-Silicon × Signal Desk Editorial Landing Page, 12-Slide Deck & Technical White Paper Generator.

Zero third-party dependencies. Generates archival ink-and-paper HTML assets with Plain-Words <-> Technical-Codes toggle,
Warm Dark Mode, SVG architectural cutaway plates, honest Multi-SME accountability states, and clean @media print parity.
"""
from __future__ import annotations

import html
from typing import Dict


def _esc(val: str) -> str:
    return html.escape(str(val or ""), quote=True)


def _editorial_appbar(name: str, active: str) -> str:
    def _link(href: str, label: str, key: str) -> str:
        cur = ' aria-current="page"' if active == key else ""
        return f'<a href="{href}"{cur}>{label}</a>'

    return f"""  <header class="sf-appbar">
    <a class="sf-appbar__brand" href="/landing">{name} <span>&middot; Signal Desk</span></a>
    <nav class="sf-appbar__nav" aria-label="Primary">
      {_link("/landing", "1. Overview", "landing")}
      {_link("/", "2. Live App", "app")}
      {_link("/whitepaper", "3. White Paper", "whitepaper")}
      {_link("/deck", "4. 12-Slide Deck", "deck")}
      {_link("/portal", "Dev Console", "portal")}
    </nav>
    <div class="sf-appbar__tools">
      <button type="button" class="sf-chip-btn" data-sf-toggle-jargon>Plain words</button>
      <button type="button" class="sf-chip-btn" data-sf-toggle-theme>Warm dark</button>
    </div>
  </header>"""


def _architecture_cutaway_svg(pass_floor_pct: float) -> str:
    """Scaled architectural cutaway SVG plate (ink, sand, single rust focal path, hatched human-review zone, >= 14px type)."""
    return f"""    <figure class="sf-plate">
      <svg viewBox="0 0 920 260" width="100%" role="img" aria-label="Four-stage verification cutaway diagram" style="display:block;max-width:920px;margin:0 auto;">
        <defs>
          <pattern id="sfHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="8" stroke="#7d7268" stroke-width="1.2" stroke-opacity="0.55" />
          </pattern>
        </defs>
        <!-- Stage 1 -->
        <rect x="16" y="28" width="188" height="164" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <path d="M32 46 L42 42 L52 46 L52 56 C52 62 47 66 42 68 C37 66 32 62 32 56 Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.4" />
        <text x="62" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">01 &middot; CLEAN</text>
        <text x="30" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Names stripped</text>
        <text x="30" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">Private IDs stay on</text>
        <text x="30" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">your own computer.</text>
        <line x1="30" y1="158" x2="188" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="30" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#211a16">Local browser only</text>

        <!-- Arrow 1 -> 2 (Single Rust Focal Path) -->
        <line x1="204" y1="112" x2="246" y2="112" stroke="#9b4019" stroke-width="2.5" />
        <polygon points="246,106 258,112 246,118" fill="#9b4019" />

        <!-- Stage 2 (Focal Rust Accent Box) -->
        <rect x="258" y="28" width="194" height="164" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="2.2" />
        <rect x="272" y="42" width="22" height="22" rx="3" fill="#f2e4e0" stroke="#9b4019" stroke-width="1.4" />
        <polyline points="277,53 281,58 290,48" fill="none" stroke="#9b4019" stroke-width="2" />
        <text x="302" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#9b4019">02 &middot; CHECK</text>
        <text x="272" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Every row tested</text>
        <text x="272" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">Must beat {pass_floor_pct:.0f}% or</text>
        <text x="272" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">file stops right here.</text>
        <line x1="272" y1="158" x2="438" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="272" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#9b4019">Pass or Stop</text>

        <!-- Arrow 2 -> 3 -->
        <line x1="452" y1="112" x2="494" y2="112" stroke="#211a16" stroke-width="1.6" />
        <polygon points="494,107 504,112 494,117" fill="#211a16" />

        <!-- Stage 3 -->
        <rect x="504" y="28" width="188" height="164" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <rect x="518" y="42" width="20" height="22" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.4" />
        <line x1="523" y1="49" x2="533" y2="49" stroke="#211a16" stroke-width="1.3" />
        <line x1="523" y1="55" x2="533" y2="55" stroke="#211a16" stroke-width="1.3" />
        <text x="546" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">03 &middot; LOGBOOK</text>
        <text x="518" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Permanent seal</text>
        <text x="518" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">Locks proof &amp; builds</text>
        <text x="518" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">printable handout.</text>
        <line x1="518" y1="158" x2="678" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="518" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#211a16">Catches any edit</text>

        <!-- Arrow 3 -> 4 (Dashed: Human Boundary) -->
        <line x1="692" y1="112" x2="732" y2="112" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="5 4" />
        <polygon points="732,107 742,112 732,117" fill="#7d7268" />

        <!-- Stage 4 (Hatched Dashed Human Accountability Zone) -->
        <rect x="742" y="28" width="164" height="164" rx="4" fill="url(#sfHatch)" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="6 4" />
        <circle cx="766" cy="53" r="10" fill="#fbf8f2" stroke="#7d7268" stroke-width="1.4" stroke-dasharray="3 2" />
        <text x="784" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">04 &middot; SIGN</text>
        <text x="754" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">People sign off</text>
        <text x="754" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#211a16">Quality &amp; security</text>
        <text x="754" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#211a16">stamp separately.</text>
        <line x1="754" y1="158" x2="894" y2="158" stroke="#7d7268" stroke-width="1" stroke-dasharray="3 3" />
        <text x="754" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">Not Yet Stamped</text>

        <!-- Dimension baseline -->
        <line x1="16" y1="224" x2="692" y2="224" stroke="#211a16" stroke-width="1" />
        <text x="260" y="246" font-family="JetBrains Mono,monospace" font-size="14" fill="#211a16">AUTOMATED BY COMPUTER (DETERMINISTIC)</text>
        <line x1="742" y1="224" x2="906" y2="224" stroke="#7d7268" stroke-width="1" stroke-dasharray="4 3" />
        <text x="746" y="246" font-family="JetBrains Mono,monospace" font-size="14" fill="#5a5047">LICENSED HUMANS</text>
      </svg>
      <figcaption class="sf-plate__cap">
        <span class="sf-plate__tag">PLATE I</span>
        <span>Solid ink borders show deterministic computer checks; the dashed hatched zone on the right marks required human specialist sign-off.</span>
      </figcaption>
    </figure>"""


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
  <title>{s_name} — Signal Desk Editorial Overview</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
  <script defer src="/ui/signal-desk.js"></script>
</head>
<body>
{_editorial_appbar(s_name, "landing")}
  <div class="sf-stepstrip">
    <span>Step 1 of 4 · Plain-English Overview &amp; Live Proof</span>
    <span>Vertical: {s_tpl} · Slug: <code>{s_slug}</code></span>
  </div>

  <main class="sf-wrap">
    <section class="sf-hero">
      <div class="sf-eyebrow" data-plain="Built for {s_buyer}" data-tech="SignalForge SaaS · {s_tpl} · {s_slug}">Built for {s_buyer}</div>
      <h1>{s_name}: <em>proof you can hand to an auditor.</em></h1>
      <p class="sf-lead">{s_pain}</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;">
        <a class="sf-btn sf-btn-primary" href="/">Open Live Workbench &rarr;</a>
        <a class="sf-btn" href="/whitepaper">Read Technical White Paper</a>
        <a class="sf-btn" href="/deck">View 12-Slide Deck</a>
        <a class="sf-btn" href="/portal">Developer Console</a>
      </div>
    </section>

    <div class="sf-kpi-bar">
      <div class="sf-kpi">
        <div class="sf-kpi-lbl" data-plain="Pass Cutoff" data-tech="Fail-Closed Gate Floor">Pass Cutoff</div>
        <div class="sf-kpi-val sf-kpi-val--focal">{pass_floor_pct:.0f}%</div>
      </div>
      <div class="sf-kpi">
        <div class="sf-kpi-lbl" data-plain="Edit-Proof Log" data-tech="21 CFR Part 11 SHA-256 Chain">Edit-Proof Log</div>
        <div class="sf-kpi-val" data-plain="Sealed" data-tech="SHA-256">Sealed</div>
      </div>
      <div class="sf-kpi">
        <div class="sf-kpi-lbl" data-plain="Auditor Handout" data-tech="PDF 1.4 + Signed ZIP">Auditor Handout</div>
        <div class="sf-kpi-val" data-plain="1 Click" data-tech="PDF + ZIP">1 Click</div>
      </div>
      <div class="sf-kpi">
        <div class="sf-kpi-lbl" data-plain="Safe for AI Tools" data-tech="JSON-RPC 2.0 POST /mcp">Safe for AI Tools</div>
        <div class="sf-kpi-val" data-plain="Built In" data-tech="Auto-MCP">Built In</div>
      </div>
    </div>

{_architecture_cutaway_svg(pass_floor_pct)}

    <!-- Law 5: 2-Second Aha Before/After Wipe + Interactive Test-a-Failure -->
    <section class="sf-wipe">
      <div class="sf-eyebrow">Before &amp; After · Why Teams Switch</div>
      <div class="sf-wipe__grid" style="margin-top:10px;">
        <div class="sf-card" style="border-style:dashed;">
          <h3>Before: Fragile Spreadsheets</h3>
          <p class="sf-read" style="margin:0;">Manual copy-paste errors, silent edits with no history, and weeks spent assembling audit folders before every review.</p>
          <div style="margin-top:10px;"><span class="sf-state-conflict">NO TAMPER PROOF</span></div>
        </div>
        <div class="sf-card">
          <h3>After: {s_name}</h3>
          <p class="sf-read" style="margin:0;">Every uploaded file is checked against the {pass_floor_pct:.0f}% floor, sealed in an append-only ledger, and exported as a verified dossier.</p>
          <div style="margin-top:10px;"><span class="sf-state-verified">CHECKED BY COMPUTER</span></div>
        </div>
      </div>
      <div style="margin-top:14px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
        <button type="button" class="sf-btn" onclick="simGate(96)">Simulate Passing Upload (96%)</button>
        <button type="button" class="sf-btn sf-btn-danger" onclick="simGate(62)">Test a Failure (62%)</button>
        <span id="simBadge" class="sf-state-waiting">NOT YET TESTED</span>
      </div>
    </section>

    <!-- Law 2: Honest Multi-SME Accountability Strip -->
    <section class="sf-card" style="margin-bottom:20px;">
      <div class="sf-eyebrow">Honest Boundaries · Who Checks What</div>
      <h2>Computer proof stops where licensed human judgment begins.</h2>
      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:12px;">
        <span class="sf-state-verified">Checked by computer · Rule math &amp; SHA-256 chain</span>
        <span class="sf-state-waiting">Waiting on Quality Lead · Release suitability</span>
        <span class="sf-state-waiting">Waiting on Security Officer · Access &amp; residency</span>
        <span class="sf-state-waiting">Waiting on Legal / Compliance · Formal sign-off</span>
      </div>
    </section>

    <div class="sf-grid">
      <div class="sf-card">
        <div class="sf-eyebrow">Pro Plan</div>
        <h2>${int(pro_usd):,} <span style="font-size:15px;color:var(--sf-muted);font-family:var(--sf-sans);">/ month</span></h2>
        <p class="sf-read" style="font-size:14.5px;">10 seats · Unlimited uploads, branded PDF 1.4 reports, SHA-256 ZIP dossiers, scoped API keys &amp; signed webhooks.</p>
        <a class="sf-btn sf-btn-primary" href="/">Start Pro Workspace</a>
      </div>
      <div class="sf-card">
        <div class="sf-eyebrow">Enterprise Plan</div>
        <h2>${int(ent_usd):,} <span style="font-size:15px;color:var(--sf-muted);font-family:var(--sf-sans);">/ month</span></h2>
        <p class="sf-read" style="font-size:14.5px;">50 seats · Dedicated PostgreSQL RLS, 21 CFR Part 11 hash chain, four-eyes approvals &amp; governed MCP runtime.</p>
        <a class="sf-btn" href="/portal">Open Enterprise Console</a>
      </div>
    </div>

    <div class="sf-boundary">
      <strong>What this page does not show:</strong> {s_charter}
    </div>
  </main>

  <footer class="sf-footer">
    <p>{s_name} · Built on <code>SignalForge Kit</code> (Sense-to-Silicon × Signal Desk UI · Zero Green · Archival Print Ready)</p>
  </footer>
  <script>
    function simGate(pct) {{
      const el = document.getElementById("simBadge");
      if (pct >= {pass_floor_pct:.0f}) {{
        el.className = "sf-state-verified";
        el.textContent = "VERIFIED PASS (" + pct + "% >= {pass_floor_pct:.0f}% FLOOR)";
      }} else {{
        el.className = "sf-state-conflict";
        el.textContent = "HOLD · CONFLICT (" + pct + "% < {pass_floor_pct:.0f}% FLOOR — BLOCKED)";
      }}
    }}
  </script>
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
    slides = [
        ("01", f"{s_name}", f"Fail-closed {s_tpl} verification built for {s_buyer}.", f"Slug: {s_slug} · Powered by SignalForge Kit"),
        ("02", "The Everyday Problem", s_pain, "Manual spreadsheets leave zero tamper-evident history and stall audits."),
        ("03", "The 2-Second Solution", f"Upload domain data, check every row against the {pass_floor_pct:.0f}% floor, and seal a SHA-256 dossier.", "Zero green hype — solid ink for verified math, hatched dashed boxes for pending humans."),
        ("04", "Target Buyers", f"Primary buyer: {s_buyer}.", "Budget already exists in QA, Security, and Regulatory Operations."),
        ("05", "How It Works (4 Stages)", "1. Browser Zero-PHI Scrub -> 2. Fail-Closed Rule Gate -> 3. Hash-Chained Ledger -> 4. Human Four-Eyes Stamp.", "Every stage produces an independently verifiable receipt."),
        ("06", "Security & Isolation", "Salted PBKDF2 auth, HS256 JWT with zero-downtime key rotation, revocable X-API-Key, and PostgreSQL RLS.", "Tenant-isolated by default from day one."),
        ("07", "Cryptographic Evidence", "One-click branded PDF 1.4 reports and SHA-256 signed ZIP bundles (MANIFEST_SHA256.json).", "A single modified byte fails closed during independent verification."),
        ("08", "AI Agent & Developer Native", "OpenAPI 3.1 explorer, zero-dep Python & TypeScript SDKs, and governed JSON-RPC 2.0 POST /mcp.", "Agents are budget-capped, tool-allowlisted, and PII-scrubbed."),
        ("09", "Pricing & Economics", f"Pro: ${int(pro_usd):,}/mo (10 seats) · Enterprise: ${int(ent_usd):,}/mo (50 seats).", "Integer-cent metered billing with automated PDF 1.4 overage statements."),
        ("10", "Automated Verification", "Verified end-to-end by signalforge verify and cloud deploy preflight.", "Non-root container deploy ready for Render, Fly.io, or customer VPC."),
        ("11", "Honest Boundaries", s_charter, "Automated checks support — never replace — licensed human specialists."),
        ("12", "Start a 3-Week Pilot", "Week 1: Atomic onboarding · Week 2: Live workload proof · Week 3: Four-eyes sign-off.", "Open the live workbench or download the signed compliance pack today."),
    ]
    slide_divs = []
    for num, title, lead, foot in slides:
        slide_divs.append(
            f"""      <article class="sf-card sf-slide" data-slide style="display:none;min-height:380px;padding:34px 36px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:3px double var(--sf-border);padding-bottom:14px;margin-bottom:22px;">
          <span class="sf-eyebrow">{s_name} · Slide {num} / 12</span>
          <span style="font-family:var(--sf-serif);font-size:clamp(2.5rem,1.5rem + 3vw,4.5rem);line-height:1;color:var(--sf-accent);font-weight:400;">{num}</span>
        </div>
        <h2 style="font-size:clamp(1.6rem,1.2rem + 1.4vw,2.4rem);margin-bottom:14px;">{title}</h2>
        <p class="sf-lead" style="font-size:19px;color:var(--sf-ink);">{lead}</p>
        <p class="sf-read" style="color:var(--sf-muted);margin-top:18px;">{foot}</p>
      </article>"""
        )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s_name} — 12-Slide Editorial Deck</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
  <script defer src="/ui/signal-desk.js"></script>
  <style>@media print {{ .sf-slide {{ display:block !important; page-break-after:always; margin-bottom:24px; }} }}</style>
</head>
<body>
{_editorial_appbar(s_name, "deck")}
  <div class="sf-stepstrip">
    <span>Step 4 of 4 · 12-Slide Executive Deck (Use &larr; / &rarr; arrow keys)</span>
    <span id="slidePos">Slide 1 of 12</span>
  </div>
  <main class="sf-wrap sf-wrap--narrow">
    {"".join(slide_divs)}
    <div class="no-print" style="display:flex;justify-content:space-between;align-items:center;margin-top:18px;gap:10px;flex-wrap:wrap;">
      <button type="button" class="sf-btn" onclick="step(-1)">&larr; Previous</button>
      <div style="display:flex;gap:8px;">
        <button type="button" class="sf-btn" onclick="window.print()">Print All 12 Slides</button>
        <a class="sf-btn sf-btn-primary" href="/">Open Live App</a>
      </div>
      <button type="button" class="sf-btn" onclick="step(1)">Next &rarr;</button>
    </div>
  </main>
  <script>
    const slides = Array.from(document.querySelectorAll("[data-slide]"));
    let idx = 0;
    function show(n) {{
      idx = (n + slides.length) % slides.length;
      slides.forEach((el, i) => {{ el.style.display = i === idx ? "block" : "none"; }});
      document.getElementById("slidePos").textContent = "Slide " + (idx + 1) + " of " + slides.length;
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
  <title>{s_name} — Archival Technical White Paper</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
  <script defer src="/ui/signal-desk.js"></script>
</head>
<body>
{_editorial_appbar(s_name, "whitepaper")}
  <div class="sf-stepstrip">
    <span>Step 3 of 4 · Archival Technical White Paper &amp; Specification</span>
    <span>Document ID: <code>WP-{s_slug.upper()}-V1</code></span>
  </div>

  <main class="sf-wrap sf-wrap--narrow">
    <header class="sf-hero">
      <div class="sf-eyebrow">Technical Monograph · {s_tpl} Verification Architecture</div>
      <h1>{s_name}: <em>deterministic proof &amp; honest human boundaries.</em></h1>
      <p class="sf-lead">Prepared for {s_buyer}. Print-ready technical specification covering fail-closed verification, tamper-evident hash chains, and multi-specialist sign-off.</p>
      <div class="no-print" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
        <button type="button" class="sf-btn sf-btn-primary" onclick="window.print()">Print / Save Archival PDF</button>
        <a class="sf-btn" href="/">Open Live Workbench</a>
        <a class="sf-btn" href="/landing">Plain-English Overview</a>
      </div>
    </header>

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 1 · Abstract &amp; Operational Gap</div>
      <h2>Why deterministic verification replaces ad-hoc review</h2>
      <p class="sf-read">{s_pain}</p>
      <p class="sf-read">{s_name} solves this with a zero-dependency, tenant-isolated workbench built on <strong>SignalForge Kit</strong>. Every uploaded dataset is validated against a {pass_floor_pct:.0f}% fail-closed threshold, chained into an immutable SHA-256 ledger, and exported as a branded PDF 1.4 report and signed ZIP dossier.</p>
    </section>

{_architecture_cutaway_svg(pass_floor_pct)}

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 2 · Multi-Specialist Accountability Matrix</div>
      <h2>Separating computer verification from human sign-off</h2>
      <table class="sf-table" style="margin-top:10px;">
        <thead><tr><th>Discipline</th><th>What Is Checked</th><th>Verification State</th></tr></thead>
        <tbody>
          <tr><td><strong>Automated Rule Engine</strong></td><td>Row-level pass rate vs. {pass_floor_pct:.0f}% floor &amp; SHA-256 hash chain</td><td><span class="sf-state-verified">CHECKED BY COMPUTER</span></td></tr>
          <tr><td><strong>Quality Assurance Lead</strong></td><td>Context validity, edge cases, and release suitability</td><td><span class="sf-state-waiting">WAITING ON QA LEAD</span></td></tr>
          <tr><td><strong>Security Officer</strong></td><td>Key rotation hygiene, residency pinning, and API key scope</td><td><span class="sf-state-waiting">WAITING ON CISO</span></td></tr>
          <tr><td><strong>Regulatory / Legal</strong></td><td>Formal submission attestation and external audit sign-off</td><td><span class="sf-state-waiting">WAITING ON LEGAL</span></td></tr>
        </tbody>
      </table>
    </section>

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 3 · Failure Modes &amp; Fail-Closed Guarantees</div>
      <h2>How the system behaves under adversarial or broken inputs</h2>
      <table class="sf-table" style="margin-top:10px;">
        <thead><tr><th>Failure Mode</th><th>System Response</th><th>Audit Proof</th></tr></thead>
        <tbody>
          <tr><td>Upload below {pass_floor_pct:.0f}% threshold</td><td>Immediate HOLD verdict (never silent pass)</td><td>Canonical SHA-256 receipt</td></tr>
          <tr><td>1-byte tamper in ZIP dossier</td><td>Independent verifier returns TAMPER_DETECTED</td><td><code>MANIFEST_SHA256.json</code> mismatch</td></tr>
          <tr><td>Insider deletion in audit table</td><td>Hash-chain verification catches broken link</td><td><code>prev_receipt_sha256</code> break</td></tr>
          <tr><td>Self-approval attempt on gate</td><td>HTTP 403 <code>self_approval_forbidden</code></td><td>Immutable vote ledger</td></tr>
        </tbody>
      </table>
    </section>

    <div class="sf-boundary">
      <strong>What this paper does not prove:</strong> {s_charter} Independent third-party attestation and licensed specialist review remain mandatory before formal external release.
    </div>
  </main>

  <footer class="sf-footer">
    <p>Archival Technical White Paper · <code>WP-{s_slug.upper()}-V1</code> · Generated by <code>SignalForge Kit</code></p>
  </footer>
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
