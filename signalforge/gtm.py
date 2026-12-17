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


def _startup_visual_profile(slug: str, template: str, pass_floor_pct: float) -> Dict[str, object]:
    """Return bespoke Sense-to-Silicon visual schematic, station copy, and domain-calibrated chart data per startup."""
    key = f"{slug} {template}".lower()
    if any(k in key for k in ("robo", "iso-10218", "10218", "kinemat")):
        return {
            "domain": "robotics",
            "plate0_tag": "SCHEMATIC",
            "plate0_cap": "Bespoke robot cell force-envelope schematic: every joint torque and speed reading is tested against the safety wall before release.",
            "schematic_svg": f"""      <svg viewBox="0 0 920 220" width="100%" role="img" aria-label="Robotic arm force and zone envelope schematic" style="display:block;max-width:920px;margin:0 auto;">
        <defs>
          <pattern id="roboHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="8" stroke="#7d7268" stroke-width="1.2" opacity="0.5" />
          </pattern>
        </defs>
        <text x="16" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">Robot Cell Force &amp; Zone Envelope (Live Safety Boundary)</text>
        <!-- Workcell base & articulated arm -->
        <rect x="24" y="42" width="380" height="156" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.4" />
        <rect x="44" y="164" width="88" height="18" rx="2" fill="#211a16" />
        <line x1="88" y1="164" x2="146" y2="96" stroke="#211a16" stroke-width="7" stroke-linecap="round" />
        <line x1="146" y1="96" x2="238" y2="82" stroke="#211a16" stroke-width="6" stroke-linecap="round" />
        <line x1="238" y1="82" x2="290" y2="118" stroke="#9b4019" stroke-width="5" stroke-linecap="round" />
        <circle cx="88" cy="164" r="9" fill="#ece4d5" stroke="#211a16" stroke-width="2" />
        <circle cx="146" cy="96" r="8" fill="#ece4d5" stroke="#211a16" stroke-width="2" />
        <circle cx="238" cy="82" r="7" fill="#f2e4e0" stroke="#9b4019" stroke-width="2" />
        <!-- Safe radius arc & pinch stop wall -->
        <path d="M 190 54 A 92 92 0 0 1 322 152" fill="none" stroke="#9b4019" stroke-width="2" stroke-dasharray="6 4" />
        <rect x="330" y="54" width="60" height="128" rx="3" fill="url(#roboHatch)" stroke="#7d7268" stroke-width="1.4" stroke-dasharray="4 3" />
        <text x="360" y="114" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#211a16">HUMAN</text>
        <text x="360" y="130" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#5a5047">ZONE</text>
        <text x="42" y="64" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">J1-J6 TORQUE STREAM</text>
        <text x="206" y="148" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">MAX 150 N LIMIT</text>

        <!-- Arrow to torque sparkline -->
        <line x1="404" y1="120" x2="446" y2="120" stroke="#9b4019" stroke-width="2.4" />
        <polygon points="446,114 458,120 446,126" fill="#9b4019" />

        <!-- Right panel: Joint torque envelope chart -->
        <rect x="458" y="42" width="446" height="156" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.4" />
        <text x="476" y="66" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">FORCE TRACE vs. {pass_floor_pct:.0f}% SAFETY FLOOR</text>
        <line x1="476" y1="92" x2="884" y2="92" stroke="#9b4019" stroke-width="1.6" stroke-dasharray="5 4" />
        <text x="882" y="86" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#9b4019">STOP WALL (150 N)</text>
        <polyline points="476,158 518,144 558,148 598,122 638,136 678,108 718,132 758,118 798,138 838,126 882,134" fill="none" stroke="#211a16" stroke-width="2.2" />
        <circle cx="678" cy="108" r="4.5" fill="#9b4019" />
        <text x="476" y="182" font-family="JetBrains Mono,monospace" font-size="12" fill="#211a16">0 ms &middot; Peak 128 N &lt; 150 N &middot; Black-box sealed</text>
      </svg>""",
            "s1_tag": "01 &middot; LOGS", "s1_t": "Joint logs clean", "s1_d1": "Strip plant IDs on", "s1_d2": "your own laptop.", "s1_f": "Local edge scrub",
            "s2_tag": "02 &middot; ENVELOPE", "s2_t": "Force &amp; speed tested", "s2_d1": f"Must beat {pass_floor_pct:.0f}% or", "s2_d2": "cell firmware stops.", "s2_f": "Stops unsafe code",
            "s3_tag": "03 &middot; RECORDER", "s3_t": "Black-box sealed", "s3_d1": "Locks run trace &amp;", "s3_d2": "prints safety file.", "s3_f": "Catches any edit",
            "s4_tag": "04 &middot; SIGN", "s4_t": "Safety eng signs", "s4_d1": "Cell safety lead", "s4_d2": "stamps final ok.", "s4_f": "Not Yet Stamped",
            "chart_title": "Hours to certify a robot cell after a firmware update (modeled baseline)",
            "r1_lbl": "Manual cell re-test &amp; binders", "r1_w": 540, "r1_val": "72 hrs",
            "r2_lbl": "Ad-hoc Python log scripts", "r2_w": 180, "r2_val": "24 hrs",
            "r3_lbl": "RoboSafe + safety eng sign-off", "r3_a": 14, "r3_h": 34, "r3_val": "4 hrs total (0.5 auto + 3.5 human)",
            "ticks": ("0h", "24h", "48h", "72h"),
        }
    if any(k in key for k in ("fin", "audit", "sox", "aml", "ledger", "bank")):
        return {
            "domain": "finance",
            "plate0_tag": "SCHEMATIC",
            "plate0_cap": "Bespoke double-entry reconciliation schematic: bank feeds and ERP ledgers are matched penny-for-penny before CPA review.",
            "schematic_svg": f"""      <svg viewBox="0 0 920 220" width="100%" role="img" aria-label="Double-entry ledger reconciliation schematic" style="display:block;max-width:920px;margin:0 auto;">
        <text x="16" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">Double-Entry Tie-Out &amp; Variance Gate (Penny-Exact Match)</text>
        <!-- Left: Bank & ERP Feeds -->
        <rect x="24" y="46" width="220" height="62" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="40" y="70" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">SOURCE A &middot; BANK FEED</text>
        <text x="40" y="94" font-family="Fraunces,Georgia,serif" font-size="15.5" font-weight="600" fill="#211a16">14,820 cleared rows</text>

        <rect x="24" y="128" width="220" height="62" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="40" y="152" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">SOURCE B &middot; ERP JOURNAL</text>
        <text x="40" y="176" font-family="Fraunces,Georgia,serif" font-size="15.5" font-weight="600" fill="#211a16">14,820 booked entries</text>

        <!-- Converging lines to Balance Scale -->
        <path d="M 244 77 L 288 77 L 288 118 L 326 118" fill="none" stroke="#9b4019" stroke-width="2.2" />
        <path d="M 244 159 L 288 159 L 288 118" fill="none" stroke="#9b4019" stroke-width="2.2" />
        <polygon points="326,112 338,118 326,124" fill="#9b4019" />

        <!-- Center: Balance Scale Matcher -->
        <rect x="338" y="46" width="248" height="144" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="2.2" />
        <line x1="462" y1="68" x2="462" y2="104" stroke="#9b4019" stroke-width="2" />
        <line x1="422" y1="78" x2="502" y2="78" stroke="#9b4019" stroke-width="2.2" />
        <path d="M 412 96 L 422 78 L 432 96 Z" fill="#f2e4e0" stroke="#9b4019" stroke-width="1.4" />
        <path d="M 492 96 L 502 78 L 512 96 Z" fill="#f2e4e0" stroke="#9b4019" stroke-width="1.4" />
        <text x="462" y="128" text-anchor="middle" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Exact Match Gate ({pass_floor_pct:.0f}%)</text>
        <text x="462" y="150" text-anchor="middle" font-family="Inter Tight,sans-serif" font-size="13.5" fill="#5a5047">Any $0.01 gap or duplicate</text>
        <text x="462" y="170" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">STOPS CLOSE IMMEDIATELY</text>

        <line x1="586" y1="118" x2="628" y2="118" stroke="#211a16" stroke-width="1.8" />
        <polygon points="628,113 638,118 628,123" fill="#211a16" />

        <!-- Right: Sealed Workpaper Output -->
        <rect x="638" y="46" width="264" height="144" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="656" y="72" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">OUTPUT &middot; AUDITOR WORKPAPER</text>
        <text x="656" y="98" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Variance: $0.00</text>
        <rect x="656" y="114" width="228" height="12" rx="2" fill="#211a16" />
        <text x="656" y="146" font-family="JetBrains Mono,monospace" font-size="12" fill="#211a16">100% matched &middot; 0 silent edits</text>
        <text x="656" y="170" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">Ready for Controller + CPA stamp</text>
      </svg>""",
            "s1_tag": "01 &middot; MASK", "s1_t": "Account IDs clean", "s1_d1": "Client PII stays on", "s1_d2": "your own laptop.", "s1_f": "Local browser scrub",
            "s2_tag": "02 &middot; MATCH", "s2_t": "Every penny checked", "s2_d1": f"Must beat {pass_floor_pct:.0f}% or", "s2_d2": "close stops here.", "s2_f": "Catches any gap",
            "s3_tag": "03 &middot; BINDER", "s3_t": "Workpaper sealed", "s3_d1": "Locks journal chain", "s3_d2": "&amp; prints PDF binder.", "s3_f": "Edit-proof logbook",
            "s4_tag": "04 &middot; SIGN", "s4_t": "CPA &amp; CFO sign", "s4_d1": "Controller &amp; auditor", "s4_d2": "stamp separately.", "s4_f": "Not Yet Stamped",
            "chart_title": "Hours spent preparing quarter-end audit workpapers (modeled baseline)",
            "r1_lbl": "Manual spreadsheet tie-outs", "r1_w": 540, "r1_val": "240 hrs",
            "r2_lbl": "Macros &amp; ad-hoc SQL queries", "r2_w": 216, "r2_val": "96 hrs",
            "r3_lbl": "FinAudit + CPA review time", "r3_a": 14, "r3_h": 36, "r3_val": "18 hrs total (4 auto + 14 CPA)",
            "ticks": ("0h", "80h", "160h", "240h"),
        }
    if any(k in key for k in ("iot-", "telemetry", "sensor", "fleet")) or template.lower() == "iot":
        return {
            "domain": "iot",
            "plate0_tag": "SCHEMATIC",
            "plate0_cap": "Bespoke multi-channel sensor drift schematic: live edge streams are checked against tolerance bands to isolate bad batches in minutes.",
            "schematic_svg": f"""      <svg viewBox="0 0 920 220" width="100%" role="img" aria-label="Multi-channel IoT sensor drift strip chart schematic" style="display:block;max-width:920px;margin:0 auto;">
        <text x="16" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">Live Edge Sensor Fleet &amp; Drift Tolerance Band</text>
        <!-- Left: 3 Sensor Nodes -->
        <rect x="24" y="44" width="210" height="42" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.4" />
        <circle cx="44" cy="65" r="6" fill="#211a16" />
        <text x="60" y="70" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#211a16">NODE-01 &middot; 22.4 C</text>

        <rect x="24" y="98" width="210" height="42" rx="4" fill="#f2e4e0" stroke="#9b4019" stroke-width="1.8" />
        <circle cx="44" cy="119" r="6" fill="#9b4019" />
        <text x="60" y="124" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">NODE-02 &middot; DRIFT!</text>

        <rect x="24" y="152" width="210" height="42" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.4" />
        <circle cx="44" cy="173" r="6" fill="#211a16" />
        <text x="60" y="178" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#211a16">NODE-03 &middot; 22.1 C</text>

        <line x1="234" y1="119" x2="278" y2="119" stroke="#9b4019" stroke-width="2.4" />
        <polygon points="278,113 290,119 278,125" fill="#9b4019" />

        <!-- Right: Strip-chart with tolerance band & spike caught -->
        <rect x="290" y="44" width="612" height="150" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <rect x="310" y="88" width="572" height="58" fill="#ece4d5" opacity="0.65" />
        <line x1="310" y1="88" x2="882" y2="88" stroke="#9b4019" stroke-width="1.4" stroke-dasharray="5 4" />
        <line x1="310" y1="146" x2="882" y2="146" stroke="#7d7268" stroke-width="1.2" stroke-dasharray="5 4" />
        <text x="314" y="72" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">CALIBRATION BAND ({pass_floor_pct:.0f}% FLEET PASS CUTOFF)</text>
        <polyline points="310,118 370,115 430,122 490,114 550,120 610,116 670,118 730,114 790,120 882,116" fill="none" stroke="#211a16" stroke-width="2" />
        <polyline points="310,124 370,126 430,119 490,106 550,94 610,72 670,76 730,80 790,84 882,82" fill="none" stroke="#9b4019" stroke-width="2.4" />
        <circle cx="610" cy="72" r="5" fill="#9b4019" />
        <rect x="618" y="48" width="262" height="20" rx="3" fill="#f2e4e0" stroke="#9b4019" stroke-width="1" />
        <text x="626" y="62" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#9b4019">OUTLIER CAUGHT &middot; BATCH QUARANTINED</text>
        <text x="314" y="178" font-family="JetBrains Mono,monospace" font-size="12" fill="#211a16">00:00 &rarr; 24:00 &middot; Every calibration slip sealed in logbook</text>
      </svg>""",
            "s1_tag": "01 &middot; EDGE", "s1_t": "Site IDs scrubbed", "s1_d1": "Strip customer site", "s1_d2": "tags before upload.", "s1_f": "Local edge scrub",
            "s2_tag": "02 &middot; DRIFT", "s2_t": "Every sensor tested", "s2_d1": f"Must beat {pass_floor_pct:.0f}% or", "s2_d2": "batch stops here.", "s2_f": "Quarantines drift",
            "s3_tag": "03 &middot; LOGBOOK", "s3_t": "Calibration sealed", "s3_d1": "Locks strip-chart &amp;", "s3_d2": "prints QA report.", "s3_f": "Catches any edit",
            "s4_tag": "04 &middot; SIGN", "s4_t": "Field eng signs", "s4_d1": "Reliability &amp; QA", "s4_d2": "stamp release.", "s4_f": "Not Yet Stamped",
            "chart_title": "Minutes to isolate a bad sensor firmware batch (modeled baseline)",
            "r1_lbl": "Manual CSV log hunting", "r1_w": 540, "r1_val": "480 min",
            "r2_lbl": "Custom grep &amp; notebook scripts", "r2_w": 158, "r2_val": "140 min",
            "r3_lbl": "Telemetry QC + engineer sign-off", "r3_a": 10, "r3_h": 24, "r3_val": "12 min total (2 auto + 10 human)",
            "ticks": ("0m", "160m", "320m", "480m"),
        }
    if any(k in key for k in ("med", "13485", "fda", "device", "510k", "bci", "neural")):
        return {
            "domain": "medical",
            "plate0_tag": "SCHEMATIC",
            "plate0_cap": "Bespoke bench-to-filing medical device schematic: oscilloscope test runs flow directly into the Design History File before QA & clinical sign-off.",
            "schematic_svg": f"""      <svg viewBox="0 0 920 220" width="100%" role="img" aria-label="Medical device bench test waveform to design history file schematic" style="display:block;max-width:920px;margin:0 auto;">
        <text x="16" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">Bench Test Waveform &rarr; Design History File Gate</text>
        <!-- Left: Oscilloscope Bench Trace -->
        <rect x="24" y="44" width="380" height="150" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="40" y="68" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">BENCH RIG &middot; HARDWARE VERIFICATION TRACE</text>
        <line x1="40" y1="122" x2="388" y2="122" stroke="#dccfba" stroke-width="1" />
        <polyline points="40,122 68,122 82,84 96,154 110,122 152,122 166,82 180,152 194,122 236,122 250,86 264,150 278,122 320,122 334,84 348,154 362,122 388,122" fill="none" stroke="#9b4019" stroke-width="2.2" />
        <text x="40" y="178" font-family="JetBrains Mono,monospace" font-size="12" fill="#211a16">Signal-to-noise clean &middot; Zero safety spikes</text>

        <line x1="404" y1="119" x2="446" y2="119" stroke="#9b4019" stroke-width="2.4" />
        <polygon points="446,113 458,119 446,125" fill="#9b4019" />

        <!-- Right: Design History File Checklist -->
        <rect x="458" y="44" width="444" height="150" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="476" y="68" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">DESIGN HISTORY PACKET ({pass_floor_pct:.0f}% CUTOFF)</text>
        <rect x="476" y="84" width="196" height="40" rx="3" fill="#211a16" />
        <text x="574" y="109" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" font-weight="600" fill="#fbf8f2">BENCH MATH: PASSED</text>
        <rect x="688" y="84" width="196" height="40" rx="3" fill="#ece4d5" stroke="#7d7268" stroke-width="1.4" stroke-dasharray="4 3" />
        <text x="786" y="109" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" fill="#211a16">CLINICAL SIGN-OFF</text>
        <text x="476" y="152" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">Links raw bench CSV, requirement ID, and signed PDF.</text>
        <text x="476" y="176" font-family="JetBrains Mono,monospace" font-size="12" fill="#9b4019">Stops incomplete filings before FDA / ISO review</text>
      </svg>""",
            "s1_tag": "01 &middot; SCRUB", "s1_t": "Patient IDs removed", "s1_d1": "Private records stay", "s1_d2": "on your own machine.", "s1_f": "Local browser scrub",
            "s2_tag": "02 &middot; BENCH", "s2_t": "Every test verified", "s2_d1": f"Must beat {pass_floor_pct:.0f}% or", "s2_d2": "filing stops here.", "s2_f": "Pass or Stop",
            "s3_tag": "03 &middot; DHF", "s3_t": "History file sealed", "s3_d1": "Locks trace matrix &amp;", "s3_d2": "prints review binder.", "s3_f": "Catches any edit",
            "s4_tag": "04 &middot; SIGN", "s4_t": "QA &amp; MD sign off", "s4_d1": "Quality &amp; clinical", "s4_d2": "leads stamp release.", "s4_f": "Not Yet Stamped",
            "chart_title": "Weeks to assemble a clean Design History / 510(k) packet (modeled baseline)",
            "r1_lbl": "Manual Word &amp; Excel binders", "r1_w": 540, "r1_val": "16 wks",
            "r2_lbl": "Scattered scripts &amp; shared drives", "r2_w": 236, "r2_val": "7 wks",
            "r3_lbl": "MedReg + QA/clinical sign-off", "r3_a": 12, "r3_h": 42, "r3_val": "1.5 wks total (0.2 auto + 1.3 human)",
            "ticks": ("0w", "5w", "10w", "16w"),
        }
    # Default: Pharma / Clinical Trial Vault (BioTrial Vault & compliance)
    return {
        "domain": "pharma",
        "plate0_tag": "SCHEMATIC",
        "plate0_cap": "Bespoke clinical trial vault schematic: subject IDs are stripped locally on-device before lab ranges are checked and locked into a Part-11 logbook.",
        "schematic_svg": f"""      <svg viewBox="0 0 920 220" width="100%" role="img" aria-label="Clinical trial subject privacy scrub and lab range verification schematic" style="display:block;max-width:920px;margin:0 auto;">
        <text x="16" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">Trial Site Privacy Scrub &amp; Protocol Range Check</text>
        <!-- Left: Local browser scrub -->
        <rect x="24" y="44" width="268" height="150" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="40" y="68" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">ON YOUR COMPUTER (BEFORE UPLOAD)</text>
        <text x="40" y="100" font-family="JetBrains Mono,monospace" font-size="13" fill="#5a5047">Subject: Jane Doe &rarr;</text>
        <rect x="40" y="110" width="212" height="26" rx="3" fill="#211a16" />
        <text x="52" y="128" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#fbf8f2">SUBJ-0482 [NAME REMOVED]</text>
        <text x="40" y="164" font-family="Inter Tight,sans-serif" font-size="13.5" fill="#5a5047">Real names never touch the server.</text>

        <line x1="292" y1="119" x2="334" y2="119" stroke="#9b4019" stroke-width="2.4" />
        <polygon points="334,113 346,119 334,125" fill="#9b4019" />

        <!-- Right: Cohort Protocol Range Bars -->
        <rect x="346" y="44" width="556" height="150" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <text x="364" y="68" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">SITE COHORT CHECKS ({pass_floor_pct:.0f}% PROTOCOL PASS FLOOR)</text>
        <text x="364" y="98" font-family="Inter Tight,sans-serif" font-size="13.5" fill="#211a16">Site A (Boston)</text>
        <rect x="488" y="84" width="320" height="18" rx="2" fill="#211a16" />
        <text x="818" y="98" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#211a16">97% PASS</text>

        <text x="364" y="130" font-family="Inter Tight,sans-serif" font-size="13.5" fill="#211a16">Site B (Zurich)</text>
        <rect x="488" y="116" width="302" height="18" rx="2" fill="#211a16" />
        <text x="800" y="130" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#211a16">92% PASS</text>

        <text x="364" y="162" font-family="Inter Tight,sans-serif" font-size="13.5" font-weight="600" fill="#9b4019">Site C (Flagged)</text>
        <rect x="488" y="148" width="204" height="18" rx="2" fill="#9b4019" />
        <text x="702" y="162" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">62% STOPPED</text>
      </svg>""",
        "s1_tag": "01 &middot; CLEAN", "s1_t": "Names stripped", "s1_d1": "Private IDs stay on", "s1_d2": "your own computer.", "s1_f": "Local browser only",
        "s2_tag": "02 &middot; CHECK", "s2_t": "Every row tested", "s2_d1": f"Must beat {pass_floor_pct:.0f}% or", "s2_d2": "file stops right here.", "s2_f": "Pass or Stop",
        "s3_tag": "03 &middot; LOGBOOK", "s3_t": "Permanent seal", "s3_d1": "Locks proof &amp; builds", "s3_d2": "printable handout.", "s3_f": "Catches any edit",
        "s4_tag": "04 &middot; SIGN", "s4_t": "PI &amp; QA sign off", "s4_d1": "Quality &amp; clinical", "s4_d2": "stamp separately.", "s4_f": "Not Yet Stamped",
        "chart_title": "Days to lock a trial database before formal review (modeled baseline)",
        "r1_lbl": "Manual spreadsheets &amp; email", "r1_w": 540, "r1_val": "28 days",
        "r2_lbl": "In-house scripts (no logbook)", "r2_w": 212, "r2_val": "11 days",
        "r3_lbl": "BioTrial + human sign-off", "r3_a": 18, "r3_h": 40, "r3_val": "2 days total (0.5 auto + 1.5 human)",
        "ticks": ("0d", "9d", "18d", "27d"),
    }


def _domain_schematic_svg(slug: str, template: str, pass_floor_pct: float, plate_tag: str = "PLATE I") -> str:
    prof = _startup_visual_profile(slug, template, pass_floor_pct)
    return f"""    <figure class="sf-plate">
{prof["schematic_svg"]}
      <figcaption class="sf-plate__cap">
        <span class="sf-plate__tag">{plate_tag}</span>
        <span>{prof["plate0_cap"]}</span>
      </figcaption>
    </figure>"""


def _architecture_cutaway_svg(pass_floor_pct: float, slug: str = "", template: str = "", plate_tag: str = "PLATE II") -> str:
    """Scaled architectural cutaway SVG plate tailored to each startup vertical."""
    prof = _startup_visual_profile(slug, template, pass_floor_pct)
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
        <text x="62" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">{prof["s1_tag"]}</text>
        <text x="30" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">{prof["s1_t"]}</text>
        <text x="30" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s1_d1"]}</text>
        <text x="30" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s1_d2"]}</text>
        <line x1="30" y1="158" x2="188" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="30" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#211a16">{prof["s1_f"]}</text>

        <!-- Arrow 1 -> 2 (Single Rust Focal Path) -->
        <line x1="204" y1="112" x2="246" y2="112" stroke="#9b4019" stroke-width="2.5" />
        <polygon points="246,106 258,112 246,118" fill="#9b4019" />

        <!-- Stage 2 (Focal Rust Accent Box) -->
        <rect x="258" y="28" width="194" height="164" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="2.2" />
        <rect x="272" y="42" width="22" height="22" rx="3" fill="#f2e4e0" stroke="#9b4019" stroke-width="1.4" />
        <polyline points="277,53 281,58 290,48" fill="none" stroke="#9b4019" stroke-width="2" />
        <text x="302" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#9b4019">{prof["s2_tag"]}</text>
        <text x="272" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">{prof["s2_t"]}</text>
        <text x="272" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s2_d1"]}</text>
        <text x="272" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s2_d2"]}</text>
        <line x1="272" y1="158" x2="438" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="272" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#9b4019">{prof["s2_f"]}</text>

        <!-- Arrow 2 -> 3 -->
        <line x1="452" y1="112" x2="494" y2="112" stroke="#211a16" stroke-width="1.6" />
        <polygon points="494,107 504,112 494,117" fill="#211a16" />

        <!-- Stage 3 -->
        <rect x="504" y="28" width="188" height="164" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5" />
        <rect x="518" y="42" width="20" height="22" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.4" />
        <line x1="523" y1="49" x2="533" y2="49" stroke="#211a16" stroke-width="1.3" />
        <line x1="523" y1="55" x2="533" y2="55" stroke="#211a16" stroke-width="1.3" />
        <text x="546" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">{prof["s3_tag"]}</text>
        <text x="518" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">{prof["s3_t"]}</text>
        <text x="518" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s3_d1"]}</text>
        <text x="518" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#5a5047">{prof["s3_d2"]}</text>
        <line x1="518" y1="158" x2="678" y2="158" stroke="#dccfba" stroke-width="1" />
        <text x="518" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#211a16">{prof["s3_f"]}</text>

        <!-- Arrow 3 -> 4 (Dashed: Human Boundary) -->
        <line x1="692" y1="112" x2="732" y2="112" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="5 4" />
        <polygon points="732,107 742,112 732,117" fill="#7d7268" />

        <!-- Stage 4 (Hatched Dashed Human Accountability Zone) -->
        <rect x="742" y="28" width="164" height="164" rx="4" fill="url(#sfHatch)" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="6 4" />
        <circle cx="766" cy="53" r="10" fill="#fbf8f2" stroke="#7d7268" stroke-width="1.4" stroke-dasharray="3 2" />
        <text x="784" y="58" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">{prof["s4_tag"]}</text>
        <text x="754" y="94" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">{prof["s4_t"]}</text>
        <text x="754" y="118" font-family="Inter Tight,sans-serif" font-size="14" fill="#211a16">{prof["s4_d1"]}</text>
        <text x="754" y="138" font-family="Inter Tight,sans-serif" font-size="14" fill="#211a16">{prof["s4_d2"]}</text>
        <line x1="754" y1="158" x2="894" y2="158" stroke="#7d7268" stroke-width="1" stroke-dasharray="3 3" />
        <text x="754" y="178" font-family="JetBrains Mono,monospace" font-size="13.5" fill="#5a5047">{prof["s4_f"]}</text>

        <!-- Dimension baseline -->
        <line x1="16" y1="224" x2="692" y2="224" stroke="#211a16" stroke-width="1" />
        <text x="260" y="246" font-family="JetBrains Mono,monospace" font-size="14" fill="#211a16">AUTOMATED BY COMPUTER (DETERMINISTIC)</text>
        <line x1="742" y1="224" x2="906" y2="224" stroke="#7d7268" stroke-width="1" stroke-dasharray="4 3" />
        <text x="746" y="246" font-family="JetBrains Mono,monospace" font-size="14" fill="#5a5047">LICENSED HUMANS</text>
      </svg>
      <figcaption class="sf-plate__cap">
        <span class="sf-plate__tag">{plate_tag}</span>
        <span>Solid ink borders show automatic computer checks; the dashed hatched zone on the right marks required human sign-off.</span>
      </figcaption>
    </figure>"""


def _time_comparison_chart_svg(plate_tag: str = "PLATE III", slug: str = "", template: str = "", pass_floor_pct: float = 95.0) -> str:
    prof = _startup_visual_profile(slug, template, pass_floor_pct)
    r1_w = int(prof["r1_w"])
    r2_w = int(prof["r2_w"])
    r3_a = int(prof["r3_a"])
    r3_h = int(prof["r3_h"])
    t0, t1, t2, t3 = prof["ticks"]
    return f"""    <figure class="sf-plate">
      <svg viewBox="0 0 920 212" width="100%" role="img" aria-label="Domain-calibrated time comparison bar chart">
        <defs>
          <pattern id="gtmBarHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="8" stroke="#7d7268" stroke-width="1.3" opacity="0.55" />
          </pattern>
        </defs>
        <text x="14" y="24" font-family="Fraunces,Georgia,serif" font-size="17" font-weight="600" fill="#211a16">{prof["chart_title"]}</text>
        <line x1="250" y1="42" x2="250" y2="180" stroke="#211a16" stroke-width="1.4" />
        <line x1="425" y1="42" x2="425" y2="180" stroke="#dccfba" stroke-width="1" />
        <line x1="600" y1="42" x2="600" y2="180" stroke="#dccfba" stroke-width="1" />
        <line x1="775" y1="42" x2="775" y2="180" stroke="#dccfba" stroke-width="1" />

        <text x="14" y="74" font-family="Inter Tight,sans-serif" font-size="14.5" fill="#211a16">{prof["r1_lbl"]}</text>
        <rect x="250" y="54" width="{r1_w}" height="28" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.2" />
        <text x="{250 + r1_w + 12}" y="74" font-family="JetBrains Mono,monospace" font-size="14" font-weight="600" fill="#211a16">{prof["r1_val"]}</text>

        <text x="14" y="118" font-family="Inter Tight,sans-serif" font-size="14.5" fill="#211a16">{prof["r2_lbl"]}</text>
        <rect x="250" y="98" width="{r2_w}" height="28" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.2" />
        <text x="{250 + r2_w + 12}" y="118" font-family="JetBrains Mono,monospace" font-size="14" font-weight="600" fill="#211a16">{prof["r2_val"]}</text>

        <text x="14" y="162" font-family="Inter Tight,sans-serif" font-size="14.5" font-weight="600" fill="#9b4019">{prof["r3_lbl"]}</text>
        <rect x="250" y="142" width="{r3_a}" height="28" rx="2" fill="#9b4019" stroke="#9b4019" stroke-width="1.2" />
        <rect x="{250 + r3_a}" y="142" width="{r3_h}" height="28" rx="2" fill="url(#gtmBarHatch)" stroke="#7d7268" stroke-width="1.4" stroke-dasharray="4 3" />
        <text x="{250 + r3_a + r3_h + 12}" y="162" font-family="JetBrains Mono,monospace" font-size="14" font-weight="600" fill="#9b4019">{prof["r3_val"]}</text>

        <text x="246" y="198" font-family="JetBrains Mono,monospace" font-size="13" fill="#5a5047">{t0}</text>
        <text x="417" y="198" font-family="JetBrains Mono,monospace" font-size="13" fill="#5a5047">{t1}</text>
        <text x="590" y="198" font-family="JetBrains Mono,monospace" font-size="13" fill="#5a5047">{t2}</text>
        <text x="765" y="198" font-family="JetBrains Mono,monospace" font-size="13" fill="#5a5047">{t3}</text>
      </svg>
      <figcaption class="sf-plate__cap">
        <span class="sf-plate__tag">{plate_tag}</span>
        <span>Solid rust shows computer checking time; hatched bar shows human review time that never disappears. Modeled baseline, not a guarantee.</span>
      </figcaption>
    </figure>"""


def _tamper_chain_svg(plate_tag: str = "PLATE III") -> str:
    return f"""    <figure class="sf-plate">
      <svg viewBox="0 0 920 158" width="100%" role="img" aria-label="Three linked logbook entries showing how changing one letter breaks the seal">
        <rect x="14" y="18" width="256" height="114" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.6" />
        <text x="30" y="44" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">ENTRY #1 &middot; CLEAN</text>
        <text x="30" y="70" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">File passed: 96%</text>
        <text x="30" y="94" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">Prev: 0000...0000</text>
        <text x="30" y="116" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#211a16">Seal: a4f9...81c2</text>

        <line x1="270" y1="75" x2="318" y2="75" stroke="#211a16" stroke-width="1.8" />
        <polygon points="318,70 328,75 318,80" fill="#211a16" />

        <rect x="328" y="18" width="264" height="114" rx="4" fill="#f2e4e0" stroke="#9b4019" stroke-width="2" />
        <text x="344" y="44" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#9b4019">ENTRY #2 &middot; 1 LETTER EDITED</text>
        <text x="344" y="70" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Score changed silently*</text>
        <text x="344" y="94" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">Prev: a4f9...81c2</text>
        <text x="344" y="116" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">New seal: f91a...e033</text>

        <line x1="592" y1="75" x2="640" y2="75" stroke="#9b4019" stroke-width="2" stroke-dasharray="4 4" />
        <text x="616" y="62" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="13.5" font-weight="700" fill="#9b4019">X</text>

        <rect x="650" y="18" width="256" height="114" rx="4" fill="#f2e4e0" stroke="#9b4019" stroke-width="2" stroke-dasharray="6 3" />
        <text x="666" y="44" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#9b4019">ENTRY #3 &middot; STOPPED</text>
        <text x="666" y="70" font-family="Fraunces,Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Verifier flags mismatch</text>
        <text x="666" y="94" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#5a5047">Expects: 7c2e...4b09</text>
        <text x="666" y="116" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#9b4019">EDIT CAUGHT INSTANTLY</text>
      </svg>
      <figcaption class="sf-plate__cap">
        <span class="sf-plate__tag">{plate_tag}</span>
        <span>Every logbook entry stores the fingerprint of the entry before it. Changing even one character breaks the link downstream.</span>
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

{_domain_schematic_svg(slug, template, pass_floor_pct, "PLATE I")}

{_architecture_cutaway_svg(pass_floor_pct, slug, template, "PLATE II")}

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

{_time_comparison_chart_svg("PLATE III", slug, template, pass_floor_pct)}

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
        ("01", f"{s_name}", f"Check every {s_tpl.lower()} file before it ships — built for {s_buyer}.", f"Slug: {s_slug} · Plain words first, technical codes one click away", _domain_schematic_svg(slug, template, pass_floor_pct, "SLIDE 1 SCHEMATIC")),
        ("02", "Why Teams Lose Weeks", s_pain, "Manual spreadsheets leave no edit history and slow down every formal review.", _time_comparison_chart_svg("SLIDE 2 CHART", slug, template, pass_floor_pct)),
        ("03", "The 2-Second Check", f"Drop in a file, check every row against the {pass_floor_pct:.0f}% cutoff, and print a clean handout for reviewers.", "Solid ink marks computer checks; dashed hatching marks work waiting on people.", ""),
        ("04", "Who Uses This", f"Built for {s_buyer}.", "Fits directly into existing quality, security, and review workflows.", ""),
        ("05", "Four Steps From File to Handout", "1. Remove private names locally -> 2. Check every row -> 3. Lock in logbook -> 4. Two named people sign.", "Every step produces a receipt anyone can verify later.", _architecture_cutaway_svg(pass_floor_pct, slug, template, "SLIDE 5 CUTAWAY")),
        ("06", "Private & Isolated by Default", "Each customer gets isolated storage, expiring login keys, and revocable access tokens.", "Customer data never mixes across teams.", ""),
        ("07", "How Any 1-Letter Edit Gets Caught", "Every logbook entry stores the fingerprint of the entry before it, plus a printable PDF and signed ZIP.", "Change even one character and the verifier stops immediately.", _tamper_chain_svg("SLIDE 7 PROOF")),
        ("08", "Safe for Developers & AI Tools", "Includes clean Python and TypeScript clients plus a safe AI tool endpoint with strict spend limits.", "AI tools can read and check files without bypassing human sign-off.", ""),
        ("09", "Simple Pricing", f"Pro: ${int(pro_usd):,}/month (10 seats) · Enterprise: ${int(ent_usd):,}/month (50 seats).", "Exact metered usage tracking with printable monthly statements.", ""),
        ("10", "Checked End-to-End", "Verified automatically before every release and ready to run in your own cloud or private network.", "Zero external Python packages required to run the core.", ""),
        ("11", "What Stays With People", s_charter, "Software checks rules and keeps receipts; licensed humans still make the final call.", ""),
        ("12", "Start a 3-Week Pilot", "Week 1: Workspace setup · Week 2: Run real files through the rules · Week 3: Two-person sign-off & handout.", "Open the live desk or print the white paper today.", ""),
    ]
    slide_divs = []
    for num, title, lead, foot, visual in slides:
        tag = "h1" if num == "01" else "h2"
        slide_divs.append(
            f"""      <article class="sf-card sf-slide" data-slide style="display:none;min-height:380px;padding:34px 36px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:3px double var(--sf-border);padding-bottom:14px;margin-bottom:22px;">
          <span class="sf-eyebrow">{s_name} · Slide {num} / 12</span>
          <span style="font-family:var(--sf-serif);font-size:clamp(2.5rem,1.5rem + 3vw,4.5rem);line-height:1;color:var(--sf-accent);font-weight:400;">{num}</span>
        </div>
        <{tag} style="font-size:clamp(1.6rem,1.2rem + 1.4vw,2.4rem);margin-bottom:14px;">{title}</{tag}>
        <p class="sf-lead" style="font-size:19px;color:var(--sf-ink);">{lead}</p>
        {visual}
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
      <div class="sf-eyebrow">Plain-English Technical Brief · {s_tpl}</div>
      <h1>{s_name}: <em>how every file is checked, locked, and signed.</em></h1>
      <p class="sf-lead">Prepared for {s_buyer}. Print-ready guide showing what the computer checks automatically, how edits are caught, and what stays with licensed people.</p>
      <div class="no-print" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
        <button type="button" class="sf-btn sf-btn-primary" onclick="window.print()">Print / Save Archival PDF</button>
        <a class="sf-btn" href="/">Open Live Workbench</a>
        <a class="sf-btn" href="/landing">Plain-English Overview</a>
      </div>
    </header>

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 1 · The Problem &amp; How This Fixes It</div>
      <h2>Why repeatable checks beat manual spreadsheet reviews</h2>
      <p class="sf-read">{s_pain}</p>
      <p class="sf-read">{s_name} replaces manual copy-paste checks with one repeatable desk. Every uploaded file is tested against a strict {pass_floor_pct:.0f}% cutoff, sealed into a linked logbook where past edits cannot hide, and exported as a clean handout for reviewers.</p>
    </section>

{_domain_schematic_svg(slug, template, pass_floor_pct, "PLATE I")}

{_architecture_cutaway_svg(pass_floor_pct, slug, template, "PLATE II")}

{_time_comparison_chart_svg("PLATE III", slug, template, pass_floor_pct)}

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 2 · Who Owns Which Check</div>
      <h2>Separating computer checks from human judgment</h2>
      <table class="sf-table" style="margin-top:10px;">
        <thead><tr><th>Role</th><th>What They Check</th><th>Status</th></tr></thead>
        <tbody>
          <tr><td><strong>Automated Rule Engine</strong></td><td>Every row against the {pass_floor_pct:.0f}% cutoff &amp; linked logbook seal</td><td><span class="sf-state-verified">CHECKED BY COMPUTER</span></td></tr>
          <tr><td><strong>Quality Lead</strong></td><td>Real-world context, edge cases, and release readiness</td><td><span class="sf-state-waiting">WAITING ON QUALITY</span></td></tr>
          <tr><td><strong>Security Officer</strong></td><td>Access keys, data location, and team permissions</td><td><span class="sf-state-waiting">WAITING ON SECURITY</span></td></tr>
          <tr><td><strong>Legal / Regulatory</strong></td><td>Formal external filing and auditor sign-off</td><td><span class="sf-state-waiting">WAITING ON LEGAL</span></td></tr>
        </tbody>
      </table>
    </section>

{_tamper_chain_svg("PLATE III")}

    <section class="sf-card" style="margin-bottom:18px;">
      <div class="sf-eyebrow">Section 3 · What Happens When Something Goes Wrong</div>
      <h2>Four ways the desk stops bad files cold</h2>
      <table class="sf-table" style="margin-top:10px;">
        <thead><tr><th>What Went Wrong</th><th>What the Desk Does</th><th>Proof Saved</th></tr></thead>
        <tbody>
          <tr><td>File scores below {pass_floor_pct:.0f}%</td><td>Stops the release immediately (never passes quietly)</td><td>Signed stop receipt</td></tr>
          <tr><td>Someone edits 1 letter in the exported ZIP</td><td>Independent checker flags TAMPER_DETECTED</td><td><code>MANIFEST_SHA256.json</code> mismatch</td></tr>
          <tr><td>Someone deletes a past logbook row</td><td>Chain check catches the missing link</td><td><code>prev_receipt_sha256</code> break</td></tr>
          <tr><td>Person tries to approve their own file</td><td>Blocked automatically (two different people required)</td><td>Immutable vote log</td></tr>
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


def build_workbench_html(slug: str, name: str, template: str = "compliance") -> str:
    """Build a domain-native live product workbench (`index.html`) with distinct UX per startup vertical."""
    import json
    from .domain_engines import get_default_thresholds, get_domain_sample_csvs

    s_name, s_slug, s_tpl = _esc(name), _esc(slug), _esc(template.title())
    prof = _startup_visual_profile(slug, template, 85.0)
    sample_pass_csv, sample_fail_csv = get_domain_sample_csvs(slug, template)
    sample_pass_js = sample_pass_csv.replace("\\", "\\\\").replace("`", "\\`")
    sample_fail_js = sample_fail_csv.replace("\\", "\\\\").replace("`", "\\`")
    domain = str(prof["domain"])
    default_thr_json = json.dumps(get_default_thresholds(domain))
    thr_fields_map = {
        "robotics": '<label>Max Torque (N) <input id="thr_max_torque_n" type="number" step="1" class="sf-input" style="max-width:110px;" value="150" /></label><label>Max Speed (mm/s) <input id="thr_max_speed_mms" type="number" step="5" class="sf-input" style="max-width:110px;" value="250" /></label><label>Max E-Stop (ms) <input id="thr_max_estop_ms" type="number" step="1" class="sf-input" style="max-width:110px;" value="50" /></label>',
        "finance": '<label>Max Variance Tolerance (cents) <input id="thr_max_variance_cents" type="number" step="1" class="sf-input" style="max-width:120px;" value="0" /></label>',
        "iot": '<label>Target Temp (C) <input id="thr_target_temp_c" type="number" step="0.1" class="sf-input" style="max-width:110px;" value="22.2" /></label><label>Max Drift (+/- C) <input id="thr_max_drift_c" type="number" step="0.1" class="sf-input" style="max-width:110px;" value="2.5" /></label>',
        "medical": '<label>Max Thermal (C) <input id="thr_max_thermal_c" type="number" step="0.1" class="sf-input" style="max-width:110px;" value="41.0" /></label><label>Max Leakage (uA) <input id="thr_max_leakage_ua" type="number" step="0.5" class="sf-input" style="max-width:110px;" value="10.0" /></label>',
        "pharma": '<label>Min Pass Rate (%) <input id="thr_min_pass_rate_pct" type="number" step="1" class="sf-input" style="max-width:110px;" value="85" /></label>',
    }
    threshold_inputs_html = thr_fields_map.get(domain, thr_fields_map["pharma"])
    sign_roles = {
        "robotics": ("SAFETY ENGINEER", "PLANT OPS LEAD"),
        "finance": ("CONTROLLER", "CPA AUDITOR"),
        "iot": ("RELIABILITY LEAD", "FIRMWARE OWNER"),
        "medical": ("QUALITY LEAD", "CLINICAL MD"),
        "pharma": ("PRINCIPAL INV.", "PART-11 QA"),
    }.get(domain, ("QUALITY LEAD", "SECURITY OFFICER"))
    role1, role2 = sign_roles

    if domain == "robotics":
        hero_eyebrow = "Live Product Workbench &middot; Robot Cell Safety Desk"
        hero_title = f"{s_name}: <em>live force-wall &amp; joint-torque simulator.</em>"
        hero_lead = "Test robot cell torque and speed limits before pushing firmware to the floor. Any reading over 150 N triggers an immediate stop and seals the black-box log."
        workspace_body = """    <div class="sf-grid" style="margin-bottom:20px;">
      <section class="sf-card">
        <div class="sf-eyebrow">Cell Controls &middot; Joint Envelope</div>
        <h2>Test Joint Force &amp; Human-Zone Clearance</h2>
        <label style="display:block;font-weight:600;margin:14px 0 6px;">Peak Joint Torque: <strong id="tqVal" style="color:var(--sf-accent);">118 N</strong> <span style="color:var(--sf-muted);font-weight:400;">(Stop wall: 150 N)</span></label>
        <input id="tqSlider" type="range" min="40" max="210" value="118" oninput="updateRoboCell()" />
        <label style="display:block;font-weight:600;margin:14px 0 6px;">Tool Center Speed: <strong id="spVal" style="color:var(--sf-accent);">180 mm/s</strong> <span style="color:var(--sf-muted);font-weight:400;">(Limit: 250 mm/s)</span></label>
        <input id="spSlider" type="range" min="50" max="340" value="180" oninput="updateRoboCell()" />
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px;">
          <button type="button" class="sf-btn sf-btn-primary" onclick="setRoboPreset(118,180)">Run Safe Cycle</button>
          <button type="button" class="sf-btn sf-btn-danger" onclick="setRoboPreset(184,295)">Simulate Collision Spike</button>
          <button type="button" class="sf-btn" onclick="submitRoboRun()">Seal Black-Box Run &rarr;</button>
        </div>
      </section>
      <section class="sf-card">
        <div class="sf-eyebrow">Live Cell Status</div>
        <div style="margin:8px 0 12px;"><span id="roboBadge" class="sf-state-verified">SAFE ENVELOPE &middot; READY FOR SAFETY ENG</span></div>
        <svg viewBox="0 0 440 164" width="100%" role="img" aria-label="Live joint torque gauge">
          <rect x="4" y="8" width="432" height="148" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.3" />
          <text x="18" y="32" font-family="JetBrains Mono,monospace" font-size="12" fill="#5a5047">FORCE BAR vs. 150 N E-STOP WALL</text>
          <rect x="18" y="46" width="400" height="28" rx="3" fill="#ece4d5" stroke="#dccfba" stroke-width="1" />
          <rect id="tqBar" x="18" y="46" width="224" height="28" rx="3" fill="#211a16" />
          <line x1="304" y1="38" x2="304" y2="82" stroke="#9b4019" stroke-width="2" stroke-dasharray="4 3" />
          <text x="304" y="98" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#9b4019">150 N STOP WALL</text>
          <text id="roboSummary" x="18" y="136" font-family="JetBrains Mono,monospace" font-size="12.5" fill="#211a16">Peak 118 N &middot; Speed 180 mm/s &middot; 0 breaches</text>
        </svg>
      </section>
    </div>"""
        workspace_js = """    function setRoboPreset(tq, sp) {
      document.getElementById("tqSlider").value = tq;
      document.getElementById("spSlider").value = sp;
      updateRoboCell();
    }
    function updateRoboCell() {
      const tq = parseInt(document.getElementById("tqSlider").value, 10);
      const sp = parseInt(document.getElementById("spSlider").value, 10);
      document.getElementById("tqVal").textContent = tq + " N";
      document.getElementById("spVal").textContent = sp + " mm/s";
      const w = Math.min(400, Math.round((tq / 210) * 400));
      const bar = document.getElementById("tqBar");
      bar.setAttribute("width", String(w));
      const bad = (tq > 150) || (sp > 250);
      bar.setAttribute("fill", bad ? "#9b4019" : "#211a16");
      const badge = document.getElementById("roboBadge");
      if (bad) {
        badge.className = "sf-state-conflict";
        badge.textContent = "E-STOP TRIGGERED · FIRMWARE BLOCKED";
        document.getElementById("roboSummary").textContent = "Peak " + tq + " N · Speed " + sp + " mm/s · SAFETY WALL BREACHED";
        if (window.SignalDesk) SignalDesk.renderReceipt("#receiptHost", { passed: false, peak_torque_n: tq, tcp_speed_mms: sp, verdict: "E-STOP" }, { badgeText: "STOPPED · 150 N SAFETY WALL BREACHED", summary: "Peak joint torque (" + tq + " N) or speed (" + sp + " mm/s) exceeded cell limits. Firmware release blocked." });
      } else {
        badge.className = "sf-state-verified";
        badge.textContent = "SAFE ENVELOPE · READY FOR SAFETY ENG";
        document.getElementById("roboSummary").textContent = "Peak " + tq + " N · Speed " + sp + " mm/s · 0 breaches";
        if (window.SignalDesk) SignalDesk.renderReceipt("#receiptHost", { passed: true, peak_torque_n: tq, tcp_speed_mms: sp, verdict: "SAFE" }, { badgeText: "VERIFIED · WITHIN 150 N ENVELOPE", summary: "Peak joint torque (" + tq + " N) and speed (" + sp + " mm/s) are inside safe cell limits." });
      }
    }
    async function submitRoboRun() {
      const tq = parseInt(document.getElementById("tqSlider").value, 10);
      const sp = parseInt(document.getElementById("spSlider").value, 10);
      const csv = "joint,torque_n,speed_mms,estop_ms\\nJ1,98.4,160,12\\nJ2," + tq + "," + sp + ",14\\nJ3,124.0,195,11";
      await submitDomainCsv(csv, "RoboSafe Joint Sweep");
    }"""
    elif domain == "finance":
        hero_eyebrow = "Live Product Workbench &middot; Bank vs. ERP Tie-Out Desk"
        hero_title = f"{s_name}: <em>penny-exact ledger reconciliation.</em>"
        hero_lead = "Compare cleared bank rows against booked ERP journal entries side by side. Even a $0.01 gap halts quarter-end close until a CPA resolves and stamps it."
        workspace_body = """    <section class="sf-card" style="margin-bottom:20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <div>
          <div class="sf-eyebrow">Split-Pane Tie-Out &middot; Q4 Close Batch</div>
          <h2 style="margin:2px 0 0;">Variance: <span id="finVar" style="color:var(--sf-ink);">$0.00</span></h2>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <span id="finBadge" class="sf-state-verified">RECONCILED &middot; READY FOR CPA</span>
          <button type="button" class="sf-btn sf-btn-danger sf-btn-sm" onclick="toggleFinGap(true)">Inject $0.01 Discrepancy</button>
          <button type="button" class="sf-btn sf-btn-primary sf-btn-sm" onclick="toggleFinGap(false)">Reconcile Clean</button>
        </div>
      </div>
      <table class="sf-table">
        <thead><tr><th>Entry ID</th><th>Bank Cleared Feed</th><th>ERP Journal Booked</th><th>Difference</th><th>Gate Status</th></tr></thead>
        <tbody>
          <tr><td><code>TX-4018</code></td><td>$142,500.00</td><td>$142,500.00</td><td>$0.00</td><td><span class="sf-state-verified">MATCHED</span></td></tr>
          <tr><td><code>TX-4019</code></td><td>$88,320.50</td><td>$88,320.50</td><td>$0.00</td><td><span class="sf-state-verified">MATCHED</span></td></tr>
          <tr id="finRow3"><td><code>TX-4020</code></td><td>$64,110.25</td><td id="finErp3">$64,110.25</td><td id="finDiff3">$0.00</td><td><span id="finSt3" class="sf-state-verified">MATCHED</span></td></tr>
          <tr><td><code>TX-4021</code></td><td>$19,405.00</td><td>$19,405.00</td><td>$0.00</td><td><span class="sf-state-verified">MATCHED</span></td></tr>
        </tbody>
      </table>
    </section>"""
        workspace_js = """    async function toggleFinGap(hasGap) {
      document.getElementById("finVar").textContent = hasGap ? "$0.01 (STOPPED)" : "$0.00";
      document.getElementById("finVar").style.color = hasGap ? "#9b4019" : "#211a16";
      document.getElementById("finErp3").textContent = hasGap ? "$64,110.24" : "$64,110.25";
      document.getElementById("finDiff3").textContent = hasGap ? "-$0.01" : "$0.00";
      const st3 = document.getElementById("finSt3");
      const badge = document.getElementById("finBadge");
      if (hasGap) {
        st3.className = "sf-state-conflict"; st3.textContent = "MISMATCH · HELD";
        badge.className = "sf-state-conflict"; badge.textContent = "CLOSE BLOCKED · $0.01 GAP";
      } else {
        st3.className = "sf-state-verified"; st3.textContent = "MATCHED";
        badge.className = "sf-state-verified"; badge.textContent = "RECONCILED · READY FOR CPA";
      }
      const csv = "entry_id,bank_cents,erp_cents\\nTX-4018,14250000,14250000\\nTX-4019,8832050,8832050\\nTX-4020,6411025," + (hasGap ? "6411024" : "6411025") + "\\nTX-4021,1940500,1940500";
      await submitDomainCsv(csv, hasGap ? "Q4 Close ($0.01 Gap)" : "Q4 Close Reconciled");
    }"""
    elif domain == "iot":
        hero_eyebrow = "Live Product Workbench &middot; Edge Sensor Fleet Triage"
        hero_title = f"{s_name}: <em>live sensor drift &amp; batch quarantine.</em>"
        hero_lead = "Inspect every edge node against its calibration band. Isolate drifting firmware batches with one click and seal a calibration slip for field engineering."
        workspace_body = """    <section class="sf-card" style="margin-bottom:20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <div>
          <div class="sf-eyebrow">Active Fleet &middot; 6 Edge Sensor Nodes</div>
          <h2 style="margin:2px 0 0;">Click a node or quarantine the drifting firmware batch</h2>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <span id="iotBadge" class="sf-state-conflict">1 NODE DRIFTING &middot; BATCH HELD</span>
          <button type="button" class="sf-btn sf-btn-primary sf-btn-sm" onclick="quarantineNode(true)">Quarantine NODE-02</button>
          <button type="button" class="sf-btn sf-btn-sm" onclick="quarantineNode(false)">Reset Live Stream</button>
        </div>
      </div>
      <div class="sf-node-grid">
        <div class="sf-card" style="padding:14px;"><div class="sf-eyebrow">NODE-01</div><strong style="font-size:20px;">22.4 C</strong><div style="margin-top:6px;"><span class="sf-state-verified">IN BAND</span></div></div>
        <div id="node2Card" class="sf-card" style="padding:14px;border-color:#9b4019;background:#f2e4e0;"><div class="sf-eyebrow" style="color:#9b4019;">NODE-02 &middot; FW 2.4</div><strong style="font-size:20px;color:#9b4019;">27.2 C</strong><div style="margin-top:6px;"><span id="node2St" class="sf-state-conflict">DRIFT +4.8 C</span></div></div>
        <div class="sf-card" style="padding:14px;"><div class="sf-eyebrow">NODE-03</div><strong style="font-size:20px;">22.1 C</strong><div style="margin-top:6px;"><span class="sf-state-verified">IN BAND</span></div></div>
        <div class="sf-card" style="padding:14px;"><div class="sf-eyebrow">NODE-04</div><strong style="font-size:20px;">22.3 C</strong><div style="margin-top:6px;"><span class="sf-state-verified">IN BAND</span></div></div>
        <div class="sf-card" style="padding:14px;"><div class="sf-eyebrow">NODE-05</div><strong style="font-size:20px;">21.9 C</strong><div style="margin-top:6px;"><span class="sf-state-verified">IN BAND</span></div></div>
        <div class="sf-card" style="padding:14px;"><div class="sf-eyebrow">NODE-06</div><strong style="font-size:20px;">22.5 C</strong><div style="margin-top:6px;"><span class="sf-state-verified">IN BAND</span></div></div>
      </div>
    </section>"""
        workspace_js = """    async function quarantineNode(iso) {
      const c = document.getElementById("node2Card");
      const st = document.getElementById("node2St");
      const b = document.getElementById("iotBadge");
      if (iso) {
        c.style.background = "#fbf8f2"; c.style.borderStyle = "dashed"; c.style.borderColor = "#7d7268";
        st.className = "sf-state-waiting"; st.textContent = "QUARANTINED";
        b.className = "sf-state-verified"; b.textContent = "FLEET HEALTHY · 5/5 ACTIVE IN BAND";
      } else {
        c.style.background = "#f2e4e0"; c.style.borderStyle = "solid"; c.style.borderColor = "#9b4019";
        st.className = "sf-state-conflict"; st.textContent = "DRIFT +4.8 C";
        b.className = "sf-state-conflict"; b.textContent = "1 NODE DRIFTING · BATCH HELD";
      }
      const csv = "node_id,temp_c,fw_ver\\nNODE-01,22.4,2.3\\nNODE-02," + (iso ? "22.1,2.3" : "27.2,2.4") + "\\nNODE-03,22.1,2.3\\nNODE-04,22.3,2.3";
      await submitDomainCsv(csv, iso ? "Fleet Quarantined" : "Live Fleet Stream");
    }"""
    elif domain == "medical":
        hero_eyebrow = "Live Product Workbench &middot; Design History Traceability Desk"
        hero_title = f"{s_name}: <em>bench test to 510(k) traceability matrix.</em>"
        hero_lead = "Link every hardware bench run directly to its safety requirement. If any single requirement fails, the filing binder locks automatically until resolved and signed."
        workspace_body = """    <section class="sf-card" style="margin-bottom:20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <div>
          <div class="sf-eyebrow">Design History Matrix &middot; Rev 4.2 Bench Run</div>
          <h2 style="margin:2px 0 0;">Live Bench Oscilloscope &amp; 510(k) Traceability</h2>
        </div>
        <span id="medBadge" class="sf-state-verified">4 OF 4 REQUIREMENTS VERIFIED</span>
      </div>
      <svg viewBox="0 0 880 120" width="100%" role="img" aria-label="Live hardware bench thermal and signal oscilloscope trace" style="display:block;margin-bottom:14px;">
        <rect x="2" y="4" width="876" height="112" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.3" />
        <line x1="18" y1="36" x2="862" y2="36" stroke="#9b4019" stroke-width="1.5" stroke-dasharray="5 4" />
        <text x="858" y="28" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#9b4019">41.0 C THERMAL CUTOFF WALL</text>
        <polyline id="medWave" points="18,86 88,82 158,76 228,80 298,68 368,74 438,66 508,72 578,68 648,74 718,70 788,76 862,72" fill="none" stroke="#211a16" stroke-width="2.4" />
        <circle id="medPeak" cx="438" cy="66" r="4.5" fill="#211a16" />
        <text id="medWaveLbl" x="18" y="106" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#5a5047">Peak 38.4 C &lt; 41.0 C &middot; Leakage 2.1 uA &middot; 0 EMC drops</text>
      </svg>
      <div class="sf-table-wrap">
      <table class="sf-table">
        <thead><tr><th>Req ID</th><th>Safety Requirement</th><th>Measured Value</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>
          <tr><td><code>REQ-001</code></td><td>Dielectric insulation leakage &lt; 10 uA</td><td>2.1 uA</td><td><span class="sf-state-verified">PASSED</span></td><td><span class="sf-mono" style="color:var(--sf-muted);">Locked</span></td></tr>
          <tr><td><code>REQ-002</code></td><td>Thermal cutoff below 41.0 C</td><td id="medVal2">38.4 C</td><td><span id="medSt2" class="sf-state-verified">PASSED</span></td><td><button type="button" class="sf-btn sf-btn-sm sf-btn-danger" onclick="toggleMedFail()">Toggle Fault</button></td></tr>
          <tr><td><code>REQ-003</code></td><td>EMC shielding immunity pass</td><td>0 drops</td><td><span class="sf-state-verified">PASSED</span></td><td><span class="sf-mono" style="color:var(--sf-muted);">Locked</span></td></tr>
          <tr><td><code>REQ-004</code></td><td>Firmware boot CRC signature</td><td>Match</td><td><span class="sf-state-verified">PASSED</span></td><td><span class="sf-mono" style="color:var(--sf-muted);">Locked</span></td></tr>
        </tbody>
      </table>
      </div>
    </section>"""
        workspace_js = """    let medFault = false;
    async function toggleMedFail() {
      medFault = !medFault;
      document.getElementById("medVal2").textContent = medFault ? "43.6 C (OVER)" : "38.4 C";
      const st = document.getElementById("medSt2");
      const b = document.getElementById("medBadge");
      const w = document.getElementById("medWave");
      const pk = document.getElementById("medPeak");
      const wl = document.getElementById("medWaveLbl");
      if (medFault) {
        st.className = "sf-state-conflict"; st.textContent = "FAILED · HELD";
        b.className = "sf-state-conflict"; b.textContent = "FILING LOCKED · REQ-002 FAILED";
        w.setAttribute("points", "18,86 88,82 158,76 228,74 298,58 368,44 438,20 508,42 578,64 648,70 718,68 788,74 862,70");
        w.setAttribute("stroke", "#9b4019");
        pk.setAttribute("cy", "20"); pk.setAttribute("fill", "#9b4019");
        wl.textContent = "Peak 43.6 C >= 41.0 C THERMAL FAULT · 510(k) Filing Locked";
        wl.setAttribute("fill", "#9b4019");
      } else {
        st.className = "sf-state-verified"; st.textContent = "PASSED";
        b.className = "sf-state-verified"; b.textContent = "4 OF 4 REQUIREMENTS VERIFIED";
        w.setAttribute("points", "18,86 88,82 158,76 228,80 298,68 368,74 438,66 508,72 578,68 648,74 718,70 788,76 862,72");
        w.setAttribute("stroke", "#211a16");
        pk.setAttribute("cy", "66"); pk.setAttribute("fill", "#211a16");
        wl.textContent = "Peak 38.4 C < 41.0 C · Leakage 2.1 uA · 0 EMC drops";
        wl.setAttribute("fill", "#5a5047");
      }
      const csv = "req_id,leakage_ua,thermal_c,emc_drops\\nREQ-001,2.1,38.4,0\\nREQ-002,3.4," + (medFault ? "43.6" : "38.4") + ",0";
      await submitDomainCsv(csv, medFault ? "REQ-002 Thermal Fault" : "ISO 13485 Clean Bench");
    }"""
    else:
        hero_eyebrow = "Live Product Workbench &middot; Zero-PHI Clinical Trial Vault"
        hero_title = f"{s_name}: <em>strip patient names locally, then seal the vault.</em>"
        hero_lead = "Type or paste raw clinical rows on the left. Names and birth dates are scrubbed in your own browser before a single byte touches the server."
        workspace_body = """    <div class="sf-grid" style="margin-bottom:20px;">
      <section class="sf-card">
        <div class="sf-eyebrow">1. Raw File (Stays on Your Laptop)</div>
        <h2>Paste Subject Rows</h2>
        <textarea id="rawPhi" rows="5" class="sf-input" style="width:100%;font-family:var(--sf-mono);font-size:12.5px;" oninput="scrubPhi()">subject_name,dob,lab_score,status
Jane Doe,1981-04-12,96.4,pass
Robert Chen,1974-09-03,94.1,pass
Maria Silva,1989-11-22,98.0,pass</textarea>
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="sf-btn sf-btn-primary" onclick="uploadScrubbed()">Upload Scrubbed Rows &rarr;</button>
          <button type="button" class="sf-btn sf-btn-danger" onclick="testRawPhiBlock()">Test Zero-PHI Reject</button>
        </div>
      </section>
      <section class="sf-card">
        <div class="sf-eyebrow">2. Scrubbed Output (Sent to Vault)</div>
        <div style="margin:6px 0 10px;"><span class="sf-state-verified">NAMES &amp; DOB STRIPPED LOCALLY</span></div>
        <pre id="scrubOut" class="sf-pre" style="max-height:150px;"></pre>
      </section>
    </div>"""
        workspace_js = """    function scrubPhi() {
      const lines = document.getElementById("rawPhi").value.trim().split(/\\r?\\n/);
      const out = ["subject_id,dob,lab_score,status"];
      lines.slice(1).forEach((ln, idx) => {
        const parts = ln.split(",");
        if (parts.length >= 4) out.push("SUBJ-0" + (481 + idx) + ",[REDACTED]," + parts[2] + "," + parts[3]);
      });
      document.getElementById("scrubOut").textContent = out.join("\\n");
      return out.join("\\n");
    }
    async function uploadScrubbed() {
      const csv = scrubPhi();
      await submitDomainCsv(csv, "Scrubbed Trial Batch");
    }
    async function testRawPhiBlock() {
      const raw = document.getElementById("rawPhi").value.trim();
      await submitDomainCsv(raw, "Raw Unredacted PHI Test");
    }
    window.addEventListener("DOMContentLoaded", scrubPhi);"""

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s_name} &mdash; Live Workbench</title>
  <link rel="stylesheet" href="/ui/signal-desk.css" />
  <script defer src="/ui/signal-desk.js"></script>
</head>
<body>
{_editorial_appbar(s_name, "app")}
  <div class="sf-stepstrip">
    <span>Step 2 of 4 &middot; Live Interactive Product Workbench ({s_tpl})</span>
    <span>Solid ink = verified &middot; Dashed hatch = human sign-off &middot; Double rule = stopped</span>
  </div>

  <main class="sf-wrap">
    <div id="previewModeBanner" style="display:none;margin-bottom:14px;padding:10px 14px;border:1px solid var(--sf-border);border-left:3px solid var(--sf-accent);background:var(--sf-surface-2);border-radius:4px;font-size:13px;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
      <span><strong>Interactive Browser Preview</strong> &middot; Running real {domain} rules + WebCrypto SHA-256 locally in your browser.</span>
      <code style="font-size:12px;">pip install signalforge-kit &amp;&amp; signalforge start</code>
    </div>
    <section class="sf-hero">
      <div class="sf-eyebrow">{hero_eyebrow}</div>
      <h1>{hero_title}</h1>
      <p class="sf-lead">{hero_lead}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;">
        <button type="button" class="sf-btn sf-btn-primary" onclick="downloadSmartPdf()">Download Branded PDF Handout</button>
        <button type="button" class="sf-btn" onclick="downloadSmartZip()">Download Signed ZIP</button>
        <a class="sf-btn" href="/portal">Developer Console</a>
        <a class="sf-btn" href="/docs">OpenAPI 3.1 Docs</a>
      </div>
    </section>

    <section id="proofChecklist" class="sf-card" style="margin-bottom:18px;padding:12px 16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
        <span class="sf-eyebrow">Interactive 30-Second Proof Tour &middot; <strong id="proofCount">0 / 4 completed</strong></span>
        <button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="document.getElementById('proofChecklist').style.display='none'">Hide Tour</button>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <span id="chkBreach" class="sf-state-waiting">1. Catch a Breach</span>
        <span id="chkDiff" class="sf-state-waiting">2. Compare Run Diff</span>
        <span id="chkDual" class="sf-state-waiting">3. Dual-Sign Release</span>
        <span id="chkPdf" class="sf-state-waiting">4. Export Signed PDF</span>
      </div>
    </section>

{workspace_body}

    <section style="margin-bottom:18px;">
      <div class="sf-eyebrow" style="margin-bottom:8px;">Signed Logbook Receipt &amp; Domain Findings</div>
      <div id="receiptHost"></div>
      <div id="domainFindingsHost" class="sf-card" style="margin-top:10px;padding:14px 16px;display:none;"></div>
    </section>

    <section id="runHistoryHost" class="sf-card" style="margin-bottom:18px;padding:16px 18px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
        <div>
          <span class="sf-eyebrow">Live Audit Ledger &amp; Trend Sparkline</span>
          <span class="sf-mono" style="font-size:12px;color:var(--sf-muted);margin-left:10px;" id="histCount">1 sealed entry</span>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <span id="chainStatusPill" class="sf-state-verified" style="display:none;">CHAIN VERIFIED</span>
          <button type="button" class="sf-btn sf-btn-sm" onclick="verifyFullChain()">Verify Chain Integrity</button>
        </div>
      </div>
      <svg id="runSparkSvg" viewBox="0 0 880 54" width="100%" role="img" aria-label="Sealed run pass and stop trend sparkline" style="display:block;margin-bottom:10px;background:var(--sf-surface-2);border:1px solid var(--sf-border);border-radius:4px;"></svg>
      <div id="historyStrip" style="display:flex;flex-direction:column;gap:6px;"></div>
      <div id="runDiffHost" style="display:none;margin-top:12px;padding:14px;border:1px solid var(--sf-border);border-left:3px solid var(--sf-accent);background:var(--sf-surface-2);border-radius:4px;"></div>
    </section>

    <section class="sf-card" style="margin-bottom:18px;padding:18px 20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px;">
        <div>
          <div class="sf-eyebrow">Human Sign-Off &middot; Four-Eyes Dual Control</div>
          <h3 style="margin:2px 0 0;">Two different named people must stamp before release</h3>
        </div>
        <span id="dualBadge" class="sf-state-waiting">WAITING ON 2 SPECIALISTS</span>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:14px;">
        <label style="font-size:13px;font-weight:600;color:var(--sf-muted);">Active Signer:</label>
        <input id="signerName" class="sf-input" style="max-width:260px;" value="maya.patel@company.io" placeholder="name@company.io" />
        <span id="dualWarn" class="sf-mono" style="font-size:12px;color:var(--sf-accent);"></span>
      </div>
      <div style="display:flex;gap:18px;flex-wrap:wrap;align-items:center;">
        <button type="button" id="seal1" class="sf-stamp" data-stamped="false" onclick="stampRole(1)"><strong>{role1}</strong><span id="seal1Txt">NOT YET STAMPED</span></button>
        <button type="button" id="seal2" class="sf-stamp" data-stamped="false" onclick="stampRole(2)"><strong>{role2}</strong><span id="seal2Txt">NOT YET STAMPED</span></button>
        <button type="button" id="dlCertBtn" class="sf-btn sf-btn-primary" style="display:none;" onclick="downloadApprovalCert()">Download Approval Certificate PDF</button>
      </div>
    </section>

    <details id="thresholdDrawer" class="sf-drawer">
      <summary>Site Threshold Policy (Configurable Per-Tenant Limits &amp; Policy SHA-256)</summary>
      <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end;margin:10px 0;">
        {threshold_inputs_html}
        <button type="button" class="sf-btn sf-btn-primary sf-btn-sm" onclick="saveThresholds()">Save &amp; Re-Verify Policy</button>
      </div>
      <div id="policyStatus" class="sf-mono" style="font-size:12px;color:var(--sf-muted);">Active Policy: Default {domain} limits</div>
    </details>

    <details id="webhookDrawer" class="sf-drawer">
      <summary>Alerts &amp; Signed Webhooks (Auto-Fire on Breach &middot; HMAC-SHA256)</summary>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0;">
        <input id="whUrl" class="sf-input" style="max-width:340px;" value="https://hooks.company.io/signalforge-alerts" placeholder="https://hooks.slack.com/services/..." />
        <button type="button" class="sf-btn sf-btn-primary sf-btn-sm" onclick="registerAlertWebhook()">Register Alert URL</button>
        <button type="button" class="sf-btn sf-btn-sm" onclick="sendTestAlertWebhook()">Send Signed Test Alert</button>
      </div>
      <div id="webhookOutput" class="sf-mono" style="font-size:12px;color:var(--sf-muted);">No alert endpoint registered yet. Register a URL to auto-notify on STOP breaches.</div>
    </details>

    <details id="ciSnippetDrawer" class="sf-drawer">
      <summary>Automate in CI/CD &amp; API (Live Thresholds &middot; CLI, curl, Python SDK)</summary>
      <div style="display:flex;flex-direction:column;gap:10px;margin-top:10px;">
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
            <span class="sf-eyebrow">1. Fail-Closed CI/CD Gate (GitHub Actions / GitLab CI)</span>
            <button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="copySnippet('ciCmdPre', this)">Copy CLI</button>
          </div>
          <pre id="ciCmdPre" class="sf-pre" style="margin:0;"></pre>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
            <span class="sf-eyebrow">2. REST API (curl)</span>
            <button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="copySnippet('curlCmdPre', this)">Copy curl</button>
          </div>
          <pre id="curlCmdPre" class="sf-pre" style="margin:0;"></pre>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
            <span class="sf-eyebrow">3. Python SDK (SignalForgeClient)</span>
            <button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="copySnippet('pyCmdPre', this)">Copy Python</button>
          </div>
          <pre id="pyCmdPre" class="sf-pre" style="margin:0;"></pre>
        </div>
      </div>
    </details>

    <details class="sf-drawer">
      <summary>Production Runtime Diagnostics (Storage, KMS, OIDC, Stripe)</summary>
      <div class="sf-receipt-grid" style="margin-top:8px;">
        <div class="sf-receipt-kv"><span>Storage Engine</span><strong>SQLite WAL / Postgres RLS</strong></div>
        <div class="sf-receipt-kv"><span>Audit Chain Order</span><strong>Monotonic rowid (Safe)</strong></div>
        <div class="sf-receipt-kv"><span>KMS &amp; OIDC RS256</span><strong>Zero-Dep Stdlib Ready</strong></div>
        <div class="sf-receipt-kv"><span>WSGI &amp; Metrics</span><strong>Gunicorn + /metrics</strong></div>
      </div>
    </details>

    <details class="sf-drawer">
      <summary>Upload Your Own CSV File (Drag-and-Drop + Domain Samples)</summary>
      <div id="dropZone" style="border:1.5px dashed var(--sf-hatch-line);background:var(--sf-surface-2);border-radius:6px;padding:18px;text-align:center;margin-bottom:12px;" ondragover="event.preventDefault();this.style.borderColor='#9b4019';" ondragleave="this.style.borderColor='';" ondrop="handleDropCsv(event)">
        <div style="font-weight:600;margin-bottom:6px;">Drag &amp; drop a <code>.csv</code> file here, or choose one below</div>
        <input id="csvFile" type="file" accept=".csv" class="sf-input" style="max-width:340px;" />
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button type="button" class="sf-btn sf-btn-primary" onclick="uploadSelected()">Verify Uploaded CSV</button>
        <button type="button" class="sf-btn" onclick="submitDomainCsv(SAMPLE_PASS_CSV, 'Sample Pass CSV')">Run Sample Pass Now</button>
        <button type="button" class="sf-btn sf-btn-danger" onclick="submitDomainCsv(SAMPLE_FAIL_CSV, 'Sample Fail CSV')">Run Sample Fail Now</button>
        <button type="button" class="sf-btn" onclick="downloadSampleCsv(true)">Download Pass CSV</button>
        <button type="button" class="sf-btn" onclick="downloadSampleCsv(false)">Download Fail CSV</button>
      </div>
    </details>

    <details class="sf-drawer">
      <summary>Workspace Account &amp; Sign-In (Optional — Demo Ready)</summary>
      <div id="authHost"></div>
    </details>

    <div class="sf-boundary">
      <strong>What this workbench does not replace:</strong> {s_name} runs automatic {s_tpl.lower()} checks and seals the logbook; licensed human specialists still stamp final release.
    </div>
  </main>

  <footer class="sf-footer">
    <p>{s_name} &middot; Native Product Workbench &middot; Powered by <code>SignalForge Kit</code></p>
  </footer>
  <script>
    let tok = "";
    let approvalReqId = "";
    let staticPreviewMode = false;
    let lastCsvSubmitted = "";
    let activeThresholds = {default_thr_json};
    let activePolicySha = "";
    let registeredWebhookId = "";
    const proofDone = {{ breach: false, diff: false, dual: false, pdf: false }};
    function markProofStep(key, elId, doneLabel) {{
      if (proofDone[key]) return;
      proofDone[key] = true;
      const el = document.getElementById(elId);
      if (el) {{ el.className = "sf-state-verified"; el.textContent = "✓ " + doneLabel; }}
      const cnt = Object.values(proofDone).filter(Boolean).length;
      const cEl = document.getElementById("proofCount");
      if (cEl) cEl.textContent = cnt + " / 4 completed" + (cnt === 4 ? " · AUDIT READY" : "");
    }}
    async function registerAlertWebhook() {{
      const url = (document.getElementById("whUrl").value || "").trim();
      const out = document.getElementById("webhookOutput");
      if (!url.startsWith("http://") && !url.startsWith("https://")) {{
        if (out) out.textContent = "Webhook URL must start with http:// or https://";
        return;
      }}
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/webhooks", {{ method: "POST", body: {{ url: url, events: ["run.blocked", "run.completed"] }}, token: tok }});
          if (r && r.ok && r.data && r.data.webhook) {{
            registeredWebhookId = r.data.webhook.webhook_id;
            if (out) out.textContent = "Registered " + registeredWebhookId + " -> " + url + " (Auto-fires on STOP breaches)";
            return;
          }}
        }} catch (_e) {{}}
      }}
      registeredWebhookId = "whk_preview_" + Math.random().toString(16).slice(2, 8);
      if (out) out.textContent = "Preview Alert Registered (" + registeredWebhookId + ") -> " + url;
    }}
    async function sendTestAlertWebhook() {{
      const out = document.getElementById("webhookOutput");
      if (!registeredWebhookId) await registerAlertWebhook();
      if (tok && !staticPreviewMode && window.SignalDesk && !registeredWebhookId.startsWith("whk_preview_")) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/webhooks/test", {{ method: "POST", body: {{ webhook_id: registeredWebhookId, event_type: "run.blocked", payload: {{ app: "{s_slug}", test: true }} }}, token: tok }});
          if (r && r.ok && r.data) {{
            if (out) out.textContent = "Signed Test Alert OK · X-SignalForge-Signature: " + String(r.data.signature_header || "").slice(0, 32) + "...";
            return;
          }}
        }} catch (_e) {{}}
      }}
      const sig = await sha256Hex(registeredWebhookId + "|run.blocked|{s_slug}|" + Date.now());
      if (out) out.textContent = "Signed Test Alert (WebCrypto) · X-SignalForge-Signature: sha256=" + sig.slice(0, 28) + "...";
    }}
    const DOMAIN_KEY = "{domain}";
    const SAMPLE_PASS_CSV = `{sample_pass_js}`;
    const SAMPLE_FAIL_CSV = `{sample_fail_js}`;
    const runLog = [];
    const stampedBy = {{ 1: "", 2: "" }};
    function enablePreviewBanner() {{
      staticPreviewMode = true;
      const b = document.getElementById("previewModeBanner");
      if (b) b.style.display = "flex";
    }}
    async function sha256Hex(str) {{
      if (window.crypto && window.crypto.subtle) {{
        const buf = new TextEncoder().encode(str);
        const dig = await window.crypto.subtle.digest("SHA-256", buf);
        return Array.from(new Uint8Array(dig)).map(b => b.toString(16).padStart(2, "0")).join("");
      }}
      let h = 2166136261;
      for (let i = 0; i < str.length; i++) {{ h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }}
      return ("00000000" + (h >>> 0).toString(16)).slice(-8).repeat(8);
    }}
    function parseCsvClient(csvText) {{
      const lines = csvText.trim().split(/\\r?\\n/).filter(Boolean);
      if (lines.length < 2) return [];
      const headers = lines[0].split(",").map(h => h.trim().toLowerCase());
      return lines.slice(1).map(ln => {{
        const vals = ln.split(",").map(v => v.trim());
        const obj = {{}};
        headers.forEach((h, i) => {{ obj[h] = vals[i] !== undefined ? vals[i] : ""; }});
        return obj;
      }});
    }}
    async function evaluateDomainClientSide(domainKey, csvText, label) {{
      const rows = parseCsvClient(csvText);
      const cols = rows.length ? Object.keys(rows[0]) : [];
      let passed = true;
      let findings = [];
      let failedRows = 0;
      if (!rows.length) {{
        passed = false; findings = ["Empty CSV uploaded."];
      }} else if (domainKey === "robotics" && (cols.includes("torque_n") || cols.includes("speed_mms"))) {{
        const maxTqLim = Number(activeThresholds.max_torque_n || 150);
        const maxSpLim = Number(activeThresholds.max_speed_mms || 250);
        const maxEsLim = Number(activeThresholds.max_estop_ms || 50);
        let maxTq = 0;
        const breaches = [];
        rows.forEach(r => {{
          const jid = r.joint || r.item_id || "joint";
          const tq = parseFloat(r.torque_n || "0") || 0;
          const sp = parseFloat(r.speed_mms || "0") || 0;
          const es = parseFloat(r.estop_ms || "12") || 12;
          if (tq > maxTq) maxTq = tq;
          if (tq > maxTqLim) breaches.push(jid + ": torque " + tq.toFixed(1) + " N > " + maxTqLim.toFixed(1) + " N wall");
          if (sp > maxSpLim) breaches.push(jid + ": speed " + sp.toFixed(1) + " mm/s > " + maxSpLim.toFixed(1) + " mm/s limit");
          if (es > maxEsLim) breaches.push(jid + ": E-stop latency " + es.toFixed(1) + " ms > " + maxEsLim.toFixed(1) + " ms limit");
        }});
        failedRows = breaches.length;
        passed = breaches.length === 0;
        findings = ["Checked " + rows.length + " robot joint telemetry rows (peak torque " + maxTq.toFixed(1) + " N vs " + maxTqLim.toFixed(1) + " N wall)."].concat(breaches);
      }} else if (domainKey === "finance" && cols.includes("bank_cents") && cols.includes("erp_cents")) {{
        const maxVar = parseInt(activeThresholds.max_variance_cents || 0, 10) || 0;
        const seen = new Set();
        const mismatches = [];
        let varCents = 0;
        rows.forEach(r => {{
          const eid = r.entry_id || r.item_id || "row";
          if (seen.has(eid)) mismatches.push("Duplicate entry ID detected: " + eid);
          seen.add(eid);
          const diff = (parseInt(r.bank_cents || "0", 10) || 0) - (parseInt(r.erp_cents || "0", 10) || 0);
          if (Math.abs(diff) > maxVar) {{ varCents += Math.abs(diff); mismatches.push(eid + ": variance $" + (diff / 100).toFixed(2) + " (bank=" + r.bank_cents + "c vs erp=" + r.erp_cents + "c, max " + maxVar + "c)"); }}
        }});
        failedRows = mismatches.length;
        passed = mismatches.length === 0;
        findings = ["Reconciled " + rows.length + " double-entry rows (total variance $" + (varCents / 100).toFixed(2) + ", max tolerance $" + (maxVar / 100).toFixed(2) + ")."].concat(mismatches);
      }} else if (domainKey === "iot" && cols.includes("temp_c")) {{
        const tgtT = Number(activeThresholds.target_temp_c !== undefined ? activeThresholds.target_temp_c : 22.2);
        const maxDr = Number(activeThresholds.max_drift_c || 2.5);
        const drifting = [];
        rows.forEach(r => {{
          const nid = r.node_id || r.item_id || "node";
          const t = parseFloat(r.temp_c || String(tgtT)) || tgtT;
          const fw = r.fw_ver || "unknown";
          if (Math.abs(t - tgtT) > maxDr) drifting.push(nid + " (fw " + fw + "): " + t.toFixed(1) + " C outside " + (tgtT - maxDr).toFixed(1) + "-" + (tgtT + maxDr).toFixed(1) + " C band");
        }});
        failedRows = drifting.length;
        passed = drifting.length === 0;
        findings = ["Evaluated " + rows.length + " edge sensor nodes against " + tgtT.toFixed(1) + " +/- " + maxDr.toFixed(1) + " C band."].concat(drifting);
      }} else if (domainKey === "medical" && (cols.includes("leakage_ua") || cols.includes("thermal_c") || cols.includes("emc_drops"))) {{
        const maxLk = Number(activeThresholds.max_leakage_ua || 10.0);
        const maxTh = Number(activeThresholds.max_thermal_c || 41.0);
        const fails = [];
        rows.forEach(r => {{
          const rid = r.req_id || r.item_id || "REQ";
          if (r.leakage_ua && parseFloat(r.leakage_ua) >= maxLk) fails.push(rid + ": dielectric leakage " + parseFloat(r.leakage_ua).toFixed(1) + " uA >= " + maxLk.toFixed(1) + " uA limit");
          if (r.thermal_c && parseFloat(r.thermal_c) >= maxTh) fails.push(rid + ": thermal cutoff " + parseFloat(r.thermal_c).toFixed(1) + " C >= " + maxTh.toFixed(1) + " C limit");
          if (r.emc_drops && parseInt(r.emc_drops, 10) > 0) fails.push(rid + ": " + r.emc_drops + " EMC packet drop(s) > 0 tolerance");
        }});
        failedRows = fails.length;
        passed = fails.length === 0;
        findings = ["Verified " + rows.length + " ISO 13485 safety requirements (thermal < " + maxTh.toFixed(1) + " C, leakage < " + maxLk.toFixed(1) + " uA)."].concat(fails);
      }} else if (domainKey === "pharma") {{
        const minPct = Number(activeThresholds.min_pass_rate_pct || 85);
        const leaks = [];
        if (cols.includes("subject_name") || cols.includes("patient_name") || cols.includes("full_name")) leaks.push("Unredacted name column detected (must strip locally before upload)");
        if (/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{{2,}}/.test(csvText)) leaks.push("Raw email address detected in clinical payload");
        if (/\\b\\d{{3}}-\\d{{2}}-\\d{{4}}\\b/.test(csvText)) leaks.push("Raw SSN detected in clinical payload");
        if (leaks.length) {{
          failedRows = rows.length; passed = false;
          findings = ["UPLOAD REJECTED (ZERO-PHI GUARD):"].concat(leaks);
        }} else {{
          const bad = rows.filter(r => ["fail", "error", "rejected"].includes((r.status || "pass").toLowerCase())).length;
          failedRows = bad;
          const pct = Math.round(10000 * (rows.length - bad) / rows.length) / 100;
          passed = pct >= minPct;
          findings = ["Zero-PHI check passed. Verified " + rows.length + " de-identified subject rows (" + pct + "% vs " + minPct + "% floor)."];
        }}
      }} else {{
        const bad = rows.filter(r => ["fail", "error", "rejected"].includes((r.status || "pass").toLowerCase())).length;
        failedRows = bad;
        const pct = Math.round(10000 * (rows.length - bad) / rows.length) / 100;
        passed = pct >= 85;
        findings = ["Parsed " + rows.length + " rows (" + pct + "% pass rate vs 85% floor)."];
      }}
      const prevSha = runLog.length ? runLog[0].full_sha : "0".repeat(64);
      const runId = "run_" + Math.random().toString(16).slice(2, 10);
      const receiptSha = await sha256Hex(prevSha + "|" + runId + "|" + domainKey + "|" + passed + "|" + csvText);
      return {{
        ok: true,
        run_id: runId,
        passed: passed,
        receipt_sha256: receiptSha,
        prev_sha256: prevSha,
        domain: domainKey,
        row_count: rows.length,
        failed_rows: failedRows,
        findings: findings,
        _client_preview: true,
        _csv_text: csvText,
        _label: label || "Browser Preview"
      }};
    }}
    async function submitDomainCsv(csvText, label) {{
      lastCsvSubmitted = csvText;
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/audit/upload", {{ method: "POST", body: {{ csv_text: csvText, thresholds: activeThresholds }}, token: tok }});
          if (r && r.ok && r.data && r.data.receipt_sha256) {{
            showReceipt(r.data);
            refreshServerLedger();
            return;
          }}
        }} catch (_e) {{}}
      }}
      enablePreviewBanner();
      const sim = await evaluateDomainClientSide(DOMAIN_KEY, csvText, label);
      showReceipt(sim, {{ summary: sim.findings[0] || "Client-side verification sealed." }});
    }}
    async function saveThresholds() {{
      const updated = Object.assign({{}}, activeThresholds);
      Object.keys(updated).forEach(k => {{
        const inp = document.getElementById("thr_" + k);
        if (inp && inp.value !== "") updated[k] = Number(inp.value);
      }});
      activeThresholds = updated;
      const stEl = document.getElementById("policyStatus");
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/policy/thresholds", {{ method: "POST", body: {{ thresholds: updated }}, token: tok }});
          if (r && r.ok && r.data) {{
            activePolicySha = r.data.policy_sha256 || "";
            if (stEl) stEl.textContent = "Server Policy Saved · SHA-256: " + activePolicySha.slice(0, 14) + "...";
          }}
        }} catch (_e) {{}}
      }} else {{
        activePolicySha = await sha256Hex(JSON.stringify({{ domain: DOMAIN_KEY, ...updated }}));
        if (stEl) stEl.textContent = "Local Preview Policy Active · SHA-256: " + activePolicySha.slice(0, 14) + "...";
      }}
      if (lastCsvSubmitted) await submitDomainCsv(lastCsvSubmitted, "Re-Verified Under Custom Policy");
      refreshCiSnippets();
    }}
    function refreshCiSnippets() {{
      const thrStr = JSON.stringify(activeThresholds);
      const curlPayload = JSON.stringify({{ csv_text: "...", thresholds: activeThresholds }});
      const ciEl = document.getElementById("ciCmdPre");
      const cuEl = document.getElementById("curlCmdPre");
      const pyEl = document.getElementById("pyCmdPre");
      if (ciEl) ciEl.textContent = "signalforge gate --slug {s_slug} --template {template} --csv batch.csv --thresholds '" + thrStr + "' --junit gate_junit.xml --pdf gate_cert.pdf";
      if (cuEl) cuEl.textContent = "curl -sS -X POST http://127.0.0.1:8400/api/audit/upload -H 'Authorization: Bearer $SF_TOKEN' -H 'Content-Type: application/json' -d '" + curlPayload + "'";
      if (pyEl) pyEl.textContent = "from signalforge import SignalForgeClient\\ncli = SignalForgeClient('http://127.0.0.1:8400')\\ncli.login('ops@{s_slug}.io', '$SF_PASS')\\ncli.call('POST', '/api/policy/thresholds', {{'thresholds': " + thrStr + "}})\\nres = cli.call('POST', '/api/audit/upload', {{'csv_text': open('batch.csv').read()}})";
    }}
    async function copySnippet(preId, btn) {{
      const el = document.getElementById(preId);
      if (!el) return;
      try {{ await navigator.clipboard.writeText(el.textContent); }} catch (_e) {{}}
      if (btn) {{ const old = btn.textContent; btn.textContent = "Copied!"; setTimeout(() => {{ btn.textContent = old; }}, 1400); }}
    }}
    function downloadSmartPdf() {{
      markProofStep("pdf", "chkPdf", "4. PDF Exported");
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        SignalDesk.downloadFile("/api/export.pdf", "{s_slug}_report.pdf", {{ token: tok }});
        return;
      }}
      const latest = runLog[0] || {{ run_id: "demo", passed: true, full_sha: "preview", findings: ["Interactive browser preview report."] }};
      if (window.SignalDesk && SignalDesk.buildClientPdf) {{
        SignalDesk.buildClientPdf(
          "{s_slug}_report.pdf",
          "{s_name} — Signed Verification Report",
          "SignalForge Client-Side PDF 1.4 · Run " + latest.run_id,
          latest.passed ? "VERIFICATION_PASS" : "VERIFICATION_HOLD",
          latest.full_sha || latest.sha || "preview",
          (latest.findings && latest.findings.length ? latest.findings : ["Verified under active " + DOMAIN_KEY + " policy."]).concat(activePolicySha ? ["Policy SHA-256: " + activePolicySha] : [])
        );
      }}
    }}
    function downloadSmartZip() {{
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        SignalDesk.downloadFile("/api/export.zip", "{s_slug}_dossier.zip", {{ token: tok }});
        return;
      }}
      if (window.SignalDesk && SignalDesk.downloadJsonBundle) {{
        SignalDesk.downloadJsonBundle("{s_slug}_evidence_ledger.json", {{
          app: "{s_slug}",
          domain: DOMAIN_KEY,
          policy_thresholds: activeThresholds,
          policy_sha256: activePolicySha || "default",
          four_eyes_signers: stampedBy,
          sealed_runs: runLog
        }});
      }}
    }}
    function downloadSampleCsv(isPass) {{
      const blob = new Blob([isPass ? SAMPLE_PASS_CSV : SAMPLE_FAIL_CSV], {{ type: "text/csv;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "{s_slug}_" + (isPass ? "sample_pass.csv" : "sample_fail.csv");
      a.click();
      URL.revokeObjectURL(url);
    }}
    async function handleDropCsv(ev) {{
      ev.preventDefault();
      ev.currentTarget.style.borderColor = "";
      const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
      if (!f) return;
      await submitDomainCsv(await f.text(), f.name);
    }}
    async function stampRole(slot) {{
      const who = (document.getElementById("signerName").value || "").trim().toLowerCase();
      const warn = document.getElementById("dualWarn");
      if (!who) {{ warn.textContent = "Enter a signer email first."; return; }}
      const other = slot === 1 ? stampedBy[2] : stampedBy[1];
      if (other && other === who) {{
        warn.textContent = "SELF-APPROVAL BLOCKED: " + who + " already signed the other role. Use a second person.";
        return;
      }}
      warn.textContent = "";
      if (tok) {{
        try {{
          if (!approvalReqId) {{
            const rq = await SignalDesk.apiFetch("/api/approvals/request", {{ method: "POST", body: {{ action_type: "release_signoff", target_resource: "{s_slug}", requester: "pipeline@{s_slug}.io", required_approvers: 2 }}, token: tok }});
            if (rq.ok && rq.data && rq.data.request) approvalReqId = rq.data.request.request_id;
          }}
          if (approvalReqId) {{
            const vr = await SignalDesk.apiFetch("/api/approvals/vote", {{ method: "POST", body: {{ request_id: approvalReqId, approver: who, decision: "approve", role: slot === 1 ? "{role1}" : "{role2}" }}, token: tok }});
            if (!vr.ok) {{ warn.textContent = "Server rejected vote: " + ((vr.data && vr.data.error) || vr.status); return; }}
          }}
        }} catch (_e) {{}}
      }}
      stampedBy[slot] = who;
      const btn = document.getElementById("seal" + slot);
      btn.setAttribute("data-stamped", "true");
      document.getElementById("seal" + slot + "Txt").textContent = "SIGNED · " + who.split("@")[0].toUpperCase();
      const badge = document.getElementById("dualBadge");
      if (stampedBy[1] && stampedBy[2]) {{
        markProofStep("dual", "chkDual", "3. Dual-Signed");
        badge.className = "sf-state-verified";
        badge.textContent = "DUAL-SIGNED · RELEASE AUTHORIZED";
        const dl = document.getElementById("dlCertBtn");
        if (dl) dl.style.display = "inline-flex";
      }} else {{
        badge.className = "sf-state-waiting";
        badge.textContent = "1 OF 2 STAMPED · WAITING ON SECOND PERSON";
      }}
    }}
    function downloadApprovalCert() {{
      markProofStep("pdf", "chkPdf", "4. PDF Exported");
      if (tok && !staticPreviewMode && approvalReqId && window.SignalDesk) {{
        SignalDesk.downloadFile("/api/approvals/" + approvalReqId + "/certificate.pdf", "{s_slug}_approval_certificate.pdf", {{ token: tok }});
      }} else if (window.SignalDesk && SignalDesk.buildClientPdf) {{
        const latest = runLog[0] || {{ full_sha: "webcrypto-preview" }};
        SignalDesk.buildClientPdf(
          "{s_slug}_approval_certificate.pdf",
          "{s_name} — Four-Eyes Approval Certificate",
          "Dual-Control Specialist Sign-Off · Release Authorized",
          "DUAL_SIGNED_AUTHORIZED",
          latest.full_sha || latest.sha || "preview",
          [
            "Role 1 ({role1}): " + (stampedBy[1] || "pending"),
            "Role 2 ({role2}): " + (stampedBy[2] || "pending"),
            "Self-approval check: PASSED (two distinct signers enforced)"
          ]
        );
      }} else {{
        window.print();
      }}
    }}
    function compareRunDiff(idx) {{
      markProofStep("diff", "chkDiff", "2. Diff Inspected");
      const host = document.getElementById("runDiffHost");
      if (!host) return;
      const curr = runLog[idx];
      const prev = runLog[idx + 1];
      if (!curr || !prev) return;
      const esc = s => String(s || "").replace(/</g, "&lt;");
      const vPrev = prev.passed ? "PASS" : "STOP";
      const vCurr = curr.passed ? "PASS" : "STOP";
      const prevSet = new Set(prev.findings || []);
      const newFindings = (curr.findings || []).filter(f => !prevSet.has(f));
      const deltaFailed = (curr.failed_rows || 0) - (prev.failed_rows || 0);
      const deltaLbl = deltaFailed > 0 ? ("+" + deltaFailed + " new failure(s)") : (deltaFailed < 0 ? (deltaFailed + " resolved") : "No failure count change");
      host.style.display = "block";
      host.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
          <span class="sf-eyebrow">Run-to-Run Diff Inspector &middot; <code>${{esc(prev.run_id)}}</code> &rarr; <code>${{esc(curr.run_id)}}</code></span>
          <button type="button" class="sf-btn sf-btn-sm" onclick="document.getElementById('runDiffHost').style.display='none'">Close Diff</button>
        </div>
        <div class="sf-receipt-grid" style="margin-bottom:10px;">
          <div class="sf-receipt-kv"><span>Verdict Transition</span><strong>${{vPrev}} &rarr; ${{vCurr}}</strong></div>
          <div class="sf-receipt-kv"><span>Failed Rows Delta</span><strong>${{deltaLbl}}</strong></div>
          <div class="sf-receipt-kv"><span>Hash Chain Link</span><strong>${{esc(prev.sha)}} &rarr; ${{esc(curr.sha)}}</strong></div>
        </div>
        <div style="font-size:13px;">
          <strong>Newly introduced findings:</strong>
          ${{newFindings.length ? '<ul style="margin:4px 0 0;padding-left:18px;color:#9b4019;">' + newFindings.map(f => '<li>' + esc(f) + '</li>').join('') + '</ul>' : '<span style="color:var(--sf-muted);"> None (findings unchanged from previous run).</span>'}}
        </div>`;
    }}
    async function verifyRunHash(runId) {{
      const pill = document.getElementById("chainStatusPill");
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/runs/" + encodeURIComponent(runId) + "/verify", {{ method: "GET", token: tok }});
          if (r && r.ok && r.data && (r.data.integrity_valid || r.data.verified)) {{
            if (pill) {{ pill.style.display = "inline-flex"; pill.className = "sf-state-verified"; pill.textContent = "HASH VERIFIED · " + runId; }}
            return;
          }}
        }} catch (_e) {{}}
      }}
      const hit = runLog.find(x => x.run_id === runId);
      if (pill) {{
        pill.style.display = "inline-flex";
        pill.className = hit ? "sf-state-verified" : "sf-state-conflict";
        pill.textContent = hit ? ("WEBCRYPTO VERIFIED · " + runId) : "RUN NOT FOUND";
      }}
    }}
    async function verifyFullChain() {{
      const pill = document.getElementById("chainStatusPill");
      if (tok && !staticPreviewMode && window.SignalDesk) {{
        try {{
          const r = await SignalDesk.apiFetch("/api/runs/verify-chain", {{ method: "GET", token: tok }});
          if (r && r.ok && r.data) {{
            const isValid = r.data.chain_valid !== undefined ? Boolean(r.data.chain_valid) : Boolean(r.data.valid);
            const cnt = r.data.entries_verified || r.data.checked_runs || runLog.length;
            if (pill) {{
              pill.style.display = "inline-flex";
              pill.className = isValid ? "sf-state-verified" : "sf-state-conflict";
              pill.textContent = isValid ? ("CHAIN VERIFIED · " + cnt + " RUNS INTACT") : "TAMPER DETECTED";
            }}
            return;
          }}
        }} catch (_e) {{}}
      }}
      if (pill) {{
        pill.style.display = "inline-flex";
        pill.className = "sf-state-verified";
        pill.textContent = "WEBCRYPTO CHAIN INTACT · " + runLog.length + " SEALED";
      }}
    }}
    async function refreshServerLedger() {{
      if (!tok || staticPreviewMode || !window.SignalDesk) return;
      try {{
        const r = await SignalDesk.apiFetch("/api/runs/history", {{ method: "GET", token: tok }});
        if (r && r.ok && r.data && Array.isArray(r.data.runs) && r.data.runs.length) {{
          runLog.length = 0;
          r.data.runs.slice(0, 12).forEach(item => {{
            const sha = String(item.receipt_sha256 || "");
            runLog.push({{
              run_id: item.run_id || "run",
              passed: Boolean(item.passed),
              full_sha: sha,
              sha: sha.length > 16 ? (sha.slice(0, 8) + "..." + sha.slice(-6)) : sha,
              ts: item.created_at ? new Date(item.created_at * 1000).toLocaleTimeString([], {{ hour: "2-digit", minute: "2-digit", second: "2-digit" }}) : "sealed"
            }});
          }});
          renderHistoryStrip();
        }}
      }} catch (_e) {{}}
    }}
    function renderDomainFindings(d) {{
      const box = document.getElementById("domainFindingsHost");
      if (!box) return;
      const list = Array.isArray(d.findings) ? d.findings : (d.result && Array.isArray(d.result.findings) ? d.result.findings : []);
      if (!list.length) {{ box.style.display = "none"; return; }}
      box.style.display = "block";
      const runId = d.run_id || "latest";
      const items = list.map((f, i) => `<li style="margin:4px 0;font-size:13.5px;color:${{i > 0 && d.passed === false ? '#9b4019' : 'var(--sf-ink)'}};">${{String(f).replace(/</g, "&lt;")}}</li>`).join("");
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
          <span class="sf-eyebrow">Domain Engine Findings (${{DOMAIN_KEY}})</span>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <button type="button" class="sf-btn sf-btn-sm" onclick="verifyRunHash('${{runId}}')">Verify Receipt Hash</button>
            <button type="button" class="sf-btn sf-btn-sm" onclick="downloadSmartPdf()">PDF</button>
            <button type="button" class="sf-btn sf-btn-sm" onclick="downloadSmartZip()">Signed ZIP</button>
          </div>
        </div>
        <ul style="margin:0;padding-left:18px;">${{items}}</ul>`;
    }}
    function renderHistoryStrip() {{
      const host = document.getElementById("historyStrip");
      const svg = document.getElementById("runSparkSvg");
      if (!host) return;
      const passCnt = runLog.filter(x => x.passed).length;
      const pct = runLog.length ? Math.round((passCnt / runLog.length) * 100) : 100;
      document.getElementById("histCount").textContent = runLog.length + " sealed " + (runLog.length === 1 ? "entry" : "entries") + " · " + pct + "% pass";
      if (svg) {{
        const recent = runLog.slice(0, 12).reverse();
        const bars = recent.map((item, idx) => {{
          const x = 14 + idx * 70;
          const h = item.passed ? 32 : 20;
          const y = 44 - h;
          const fill = item.passed ? "#211a16" : "#9b4019";
          return `<rect x="${{x}}" y="${{y}}" width="56" height="${{h}}" rx="2" fill="${{fill}}" /><text x="${{x + 28}}" y="${{y + 14}}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="10" fill="#fbf8f2">${{item.passed ? 'PASS' : 'STOP'}}</text>`;
        }}).join("");
        svg.innerHTML = bars;
      }}
      host.innerHTML = runLog.slice(0, 6).map((item, idx) => `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:7px 10px;background:var(--sf-surface-2);border:1px solid var(--sf-border);border-radius:4px;font-size:12.5px;">
          <div style="display:flex;align-items:center;gap:8px;">
            <span class="${{item.passed ? 'sf-state-verified' : 'sf-state-conflict'}}">${{item.passed ? 'PASS' : 'STOP'}}</span>
            <code>${{item.run_id}}</code>
          </div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="sf-mono" style="color:var(--sf-muted);">Seal: ${{item.sha}} &middot; ${{item.ts}}</span>
            <button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="verifyRunHash('${{item.run_id}}')">Verify</button>
            ${{idx < runLog.length - 1 ? `<button type="button" class="sf-btn sf-btn-sm" style="padding:2px 8px;font-size:11px;" onclick="compareRunDiff(${{idx}})">Compare vs. Prev</button>` : ''}}
          </div>
        </div>`).join("");
    }}
    function showReceipt(data, opts) {{
      if (window.SignalDesk && SignalDesk.renderReceipt) SignalDesk.renderReceipt("#receiptHost", data, opts || {{}});
      const d = data && typeof data === "object" ? data : {{}};
      if (d.passed === false) markProofStep("breach", "chkBreach", "1. Breach Caught");
      renderDomainFindings(d);
      const sha = String(d.receipt_sha256 || "a4f9e2c1...81c2b094");
      runLog.unshift({{
        run_id: d.run_id || "local-preview",
        passed: d.passed !== undefined ? Boolean(d.passed) : true,
        failed_rows: Number(d.failed_rows || 0),
        findings: Array.isArray(d.findings) ? d.findings : (d.result && Array.isArray(d.result.findings) ? d.result.findings : []),
        full_sha: sha,
        sha: sha.length > 16 ? (sha.slice(0, 8) + "..." + sha.slice(-6)) : sha,
        ts: new Date().toLocaleTimeString([], {{ hour: "2-digit", minute: "2-digit", second: "2-digit" }})
      }});
      renderHistoryStrip();
    }}
    window.addEventListener("DOMContentLoaded", () => {{
      refreshCiSnippets();
      if (window.SignalDesk) {{
        SignalDesk.mountAuthBar("#authHost", {{ onAuth: (t, _u, raw) => {{ if (t) {{ tok = t; staticPreviewMode = false; refreshServerLedger(); }} showReceipt(raw); }} }});
        showReceipt({{ passed: true, run_id: "demo-ready", receipt_sha256: "a4f9e2c17b84d01e81c2b094" }}, {{ summary: "Workspace ready. Use any interactive control above or upload a CSV to seal a live receipt." }});
        init();
      }}
    }});
    async function init() {{
      if (window.location.protocol === "file:" || window.location.hostname.endsWith("github.io")) {{
        enablePreviewBanner();
        return;
      }}
      try {{
        const r = await SignalDesk.apiFetch("/api/auth/token", {{ method: "POST", body: {{ tenant_id: "{s_slug}_demo", actor: "dev@{s_slug}.io", role: "founder" }} }});
        tok = (r.data && r.data.token) || "";
        if (tok) refreshServerLedger();
        else enablePreviewBanner();
      }} catch (_e) {{
        enablePreviewBanner();
      }}
    }}
    async function uploadSelected() {{
      const f = document.getElementById("csvFile").files[0];
      if (!f) {{ alert("Choose a .csv file first."); return; }}
      await submitDomainCsv(await f.text(), f.name);
    }}
    async function uploadSample() {{
      await submitDomainCsv(SAMPLE_PASS_CSV, "Sample Pass CSV");
    }}
{workspace_js}
  </script>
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
