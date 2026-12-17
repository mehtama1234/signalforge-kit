import React, { useEffect, useState } from "react";
import { Button, StatusTag } from "@mehtama1234/signal-desk-ui";
import type { VerticalId } from "../data/startups";

interface Props {
  open: boolean;
  onClose: () => void;
  onJumpTo: (id: VerticalId) => void;
}

interface Slide {
  kicker: string;
  title: string;
  bigNumber: string;
  bigCaption: string;
  body: string;
  bullets: string[];
  jumpId?: VerticalId;
  jumpLabel?: string;
}

const SLIDES: Slide[] = [
  {
    kicker: "SLIDE 1 OF 10 · THE PROBLEM",
    title: "High-stakes teams still check safety and money in spreadsheets",
    bigNumber: "72–240 hrs",
    bigCaption: "spent per batch copying files, checking limits by hand, and chasing email sign-offs",
    body: "When an auditor asks 'Which exact file did you check?' or 'Which two qualified people approved it?', spreadsheets and chat messages cannot prove it.",
    bullets: [
      "One missed row can ship an unsafe robot update or delay a financial close by weeks.",
      "People copy-paste numbers between tools, breaking the trail of who changed what.",
      "Every team ends up rebuilding the same upload, logging, and PDF scripts from scratch."
    ]
  },
  {
    kicker: "SLIDE 2 OF 10 · THE ANSWER",
    title: "One shared safety engine underneath, five ready products on top",
    bigNumber: "1 → 5",
    bigCaption: "one zero-dependency core engine powers five complete vertical products",
    body: "SignalForge runs the exact same computer check every time, locks the result in a tamper-proof logbook, and blocks release until two different named people stamp it.",
    bullets: [
      "Zero external runtime packages — nothing breaks when a third-party library changes.",
      "Runs on a laptop, inside a factory air-gapped server, or in a multi-company cloud.",
      "Every product prints a clean, auditor-ready PDF packet with one click."
    ]
  },
  {
    kicker: "SLIDE 3 OF 10 · HOW IT WORKS",
    title: "Four simple steps from raw file to signed auditor PDF",
    bigNumber: "29.5 ms",
    bigCaption: "typical live check time per file — fast enough to stop bad releases automatically",
    body: "The computer handles the fast, repeatable math. Licensed humans still make the final call, and the system proves who did which part.",
    bullets: [
      "1. Drop a file (or scrub private patient names right inside the browser).",
      "2. Computer checks every row against your site's saved limits.",
      "3. Result is sealed with a digital fingerprint chained to every run before it.",
      "4. Two different specialists stamp approval and download the PDF handout."
    ]
  },
  {
    kicker: "SLIDE 4 OF 10 · PRODUCT 1",
    title: "RoboSafe — Stop an unsafe robot update before it hits the factory floor",
    bigNumber: "150 N",
    bigCaption: "human-contact push limit checked automatically on every wrist joint",
    body: "Factory robot teams test new software updates before putting them near workers. RoboSafe checks wrist push force, travel speed, and emergency-stop reaction time.",
    bullets: [
      "Blocks release automatically if any joint pushes past 150 N or stops slower than 50 ms.",
      "Shows side-by-side changes between the old working version and the new update.",
      "Requires both a Safety Engineer and a Floor Lead to stamp before shipping."
    ],
    jumpId: "robosafe",
    jumpLabel: "Open RoboSafe Desk"
  },
  {
    kicker: "SLIDE 5 OF 10 · PRODUCT 2",
    title: "FinAudit — Catch even a one-cent mismatch before closing the quarter",
    bigNumber: "$0.00",
    bigCaption: "exact penny match required between the company ledger and the bank file",
    body: "Accounting teams spend weeks hunting down tiny rounding gaps and missing receipts. FinAudit compares every transaction automatically and stops the close if even $0.01 is off.",
    bullets: [
      "Reconciles sub-ledger rows against bank wires down to the exact cent.",
      "Tracks four separate sign-off desks (Cash, Revenue, Taxes, Final Close).",
      "Builds a single locked evidence packet ready for external auditors."
    ],
    jumpId: "finaudit",
    jumpLabel: "Open FinAudit Desk"
  },
  {
    kicker: "SLIDE 6 OF 10 · PRODUCT 3",
    title: "IoT QC — Spot a drifting room sensor before it spoils a whole day of readings",
    bigNumber: "2.0%",
    bigCaption: "maximum allowed drift before a sensor is paused from live dashboards",
    body: "Warehouses, greenhouses, and cold rooms rely on dozens of small sensors. When one unit starts drifting hot, IoT QC pauses that one box while keeping the rest of the room running.",
    bullets: [
      "Maps all room sensors live so operators see which exact unit drifted.",
      "24-hour grid shows normal hours in ink and paused hours with clean hatching.",
      "Leaves a full maintenance receipt when the technician recalibrates the unit."
    ],
    jumpId: "iot",
    jumpLabel: "Open IoT QC Desk"
  },
  {
    kicker: "SLIDE 7 OF 10 · PRODUCT 4",
    title: "MedReg — Check wearable patch heat and shock safety before lab filing",
    bigNumber: "41.0 °C",
    bigCaption: "skin-contact heat ceiling checked across every probe on the medical patch",
    body: "Medical device makers must prove a wearable won't burn skin or leak current. MedReg checks every lab trace and clearly marks what the tool checks versus what the FDA decides.",
    bullets: [
      "Interactive patch diagram lets engineers inspect heater, battery, and skin probes.",
      "Honest scope rings clearly separate automatic checks from formal lab review.",
      "Locks the submission folder if any probe crosses 41.0 °C."
    ],
    jumpId: "medreg",
    jumpLabel: "Open MedReg Desk"
  },
  {
    kicker: "SLIDE 8 OF 10 · PRODUCT 5",
    title: "BioTrial — Scrub patient names in the browser before a single byte uploads",
    bigNumber: "0 bytes",
    bigCaption: "of real patient names, birthdays, emails, or ID numbers ever reach the server",
    body: "Clinical study coordinators cannot risk leaking patient identities. BioTrial strips private fields locally in the browser and replaces them with clean study codes.",
    bullets: [
      "Live browser scrubber catches names, dates of birth, emails, and SSNs instantly.",
      "Blocks upload completely if an un-scrubbed file is accidentally dropped.",
      "Tracks study readiness across sites and prints a clean privacy receipt."
    ],
    jumpId: "biotrial",
    jumpLabel: "Open BioTrial Desk"
  },
  {
    kicker: "SLIDE 9 OF 10 · BUILT FOR REAL PRODUCTION",
    title: "Verified end to end — not a mockup or slideware",
    bigNumber: "71 suites",
    bigCaption: "of automated tests, live browser checks, and security drills passing today",
    body: "Every check in this studio is backed by real code: database rollbacks, company-to-company isolation, burst load tests, and zero accessibility errors.",
    bullets: [
      "Company A cannot read or edit Company B's files (enforced at the database layer).",
      "Same person cannot stamp both sign-off slots — server returns a hard 403 block.",
      "Zero console errors, zero horizontal overflow, and full keyboard navigation."
    ]
  },
  {
    kicker: "SLIDE 10 OF 10 · 3-WEEK PILOT",
    title: "Start with one real file in Week 1, hand an auditor PDF in Week 3",
    bigNumber: "21 days",
    bigCaption: "from first install to a real two-person signed PDF in your auditor's hands",
    body: "No six-month consulting project. Pick one painful check, run your real files side by side with your current process, and measure the hours saved.",
    bullets: [
      "Week 1: Install locally or in your cloud and enter your site's real safety limits.",
      "Week 2: Run real daily files side by side with your existing spreadsheets.",
      "Week 3: Turn on two-person sign-off and hand the first locked PDF to your auditor."
    ]
  }
];

export function ExecutiveDeckModal({ open, onClose, onJumpTo }: Props) {
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "ArrowRight" || e.key === "PageDown") {
        e.preventDefault();
        setIdx((v) => Math.min(SLIDES.length - 1, v + 1));
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        setIdx((v) => Math.max(0, v - 1));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const slide = SLIDES[idx];

  const printAllSlides = () => {
    const win = window.open("", "_blank");
    if (!win) {
      window.print();
      return;
    }
    const html = `<!doctype html><html><head><title>SignalForge Studio · 10-Slide Deck</title><style>
      body{font-family:Georgia,serif;color:#2b2622;background:#f3ede2;margin:0;padding:24px}
      .slide{background:#fbf7f0;border:1px solid #d8cfc0;padding:32px;margin-bottom:24px;page-break-after:always;border-radius:4px}
      .kicker{font-family:sans-serif;font-size:11px;letter-spacing:1.2px;color:#9a4a22;font-weight:700}
      h1{margin:10px 0 12px;font-size:28px;line-height:1.2}
      .num{font-size:40px;font-weight:700;color:#9a4a22;margin:12px 0 4px}
      .cap{font-family:sans-serif;font-size:13px;color:#5a5047;margin-bottom:18px}
      p{font-size:16px;line-height:1.55;max-width:680px}
      ul{padding-left:20px;line-height:1.65;font-size:15px}
    </style></head><body>${SLIDES.map(
      (s) =>
        `<section class="slide"><div class="kicker">${s.kicker}</div><h1>${s.title}</h1><div class="num">${s.bigNumber}</div><div class="cap">${s.bigCaption}</div><p>${s.body}</p><ul>${s.bullets.map((b) => `<li>${b}</li>`).join("")}</ul></section>`
    ).join("")}</body></html>`;
    win.document.write(html);
    win.document.close();
    win.focus();
    win.print();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="SignalForge 10-slide plain-English executive deck"
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(25,22,19,0.68)",
        display: "grid",
        placeItems: "center",
        zIndex: 120,
        padding: 16
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "var(--sd-card, #fbf7f0)",
          color: "var(--sd-ink, #2b2622)",
          border: "1px solid var(--sd-line, #d8cfc0)",
          borderRadius: 6,
          maxWidth: 820,
          width: "100%",
          padding: "24px 28px",
          boxShadow: "0 20px 56px rgba(0,0,0,0.34)"
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Deck Bar */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 18, borderBottom: "1px solid var(--sd-line, #d8cfc0)", paddingBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <StatusTag kind="public">{slide.kicker}</StatusTag>
            <span style={{ fontSize: 12, color: "var(--sd-muted, #5a5047)" }}>Use ← / → keys</span>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Button size="sm" variant="secondary" onClick={printAllSlides}>
              Print all 10 slides
            </Button>
            <Button size="sm" variant="secondary" onClick={onClose}>
              Close (Esc)
            </Button>
          </div>
        </div>

        {/* Slide Main Content */}
        <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.55fr) minmax(200px, 0.85fr)", gap: 22, alignItems: "start" }}>
          <div>
            <h2 style={{ margin: "0 0 12px", fontFamily: "var(--sd-serif)", fontSize: 28, lineHeight: 1.2 }}>
              {slide.title}
            </h2>
            <p style={{ margin: "0 0 16px", fontSize: 15, lineHeight: 1.6, color: "var(--sd-muted, #5a5047)" }}>
              {slide.body}
            </p>
            <ul style={{ margin: 0, paddingLeft: 18, lineHeight: 1.75, fontSize: 14 }}>
              {slide.bullets.map((b) => (
                <li key={b} style={{ marginBottom: 6 }}>
                  {b}
                </li>
              ))}
            </ul>
          </div>

          <div
            style={{
              background: "var(--sd-sand, #ece4d5)",
              border: "1px solid var(--sd-line, #d8cfc0)",
              borderRadius: 4,
              padding: "20px 18px"
            }}
          >
            <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.08em", textTransform: "uppercase", color: "var(--sd-muted, #5a5047)", marginBottom: 8 }}>
              Key Figure
            </div>
            <div style={{ fontFamily: "var(--sd-serif)", fontSize: 40, fontWeight: 700, lineHeight: 1.05, color: "var(--sd-rust, #9a4a22)", marginBottom: 10 }}>
              {slide.bigNumber}
            </div>
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.5, color: "var(--sd-ink, #2b2622)" }}>
              {slide.bigCaption}
            </p>
            {slide.jumpId && slide.jumpLabel && (
              <div style={{ marginTop: 16 }}>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => {
                    onJumpTo(slide.jumpId!);
                    onClose();
                  }}
                >
                  {slide.jumpLabel} →
                </Button>
              </div>
            )}
          </div>
        </div>

        {/* Footer Controls + Slide Dots */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginTop: 22, paddingTop: 14, borderTop: "1px solid var(--sd-line, #d8cfc0)" }}>
          <Button size="sm" variant="secondary" disabled={idx === 0} onClick={() => setIdx((v) => Math.max(0, v - 1))}>
            ← Previous
          </Button>

          <div style={{ display: "flex", gap: 6, alignItems: "center" }} aria-label="Slide selector">
            {SLIDES.map((s, i) => (
              <button
                key={s.kicker}
                type="button"
                aria-label={`Go to slide ${i + 1}`}
                aria-current={i === idx ? "true" : undefined}
                onClick={() => setIdx(i)}
                style={{
                  width: i === idx ? 22 : 8,
                  height: 8,
                  borderRadius: 99,
                  border: "none",
                  cursor: "pointer",
                  padding: 0,
                  background: i === idx ? "var(--sd-rust, #9a4a22)" : "var(--sd-line, #d8cfc0)",
                  transition: "width 140ms ease"
                }}
              />
            ))}
          </div>

          <Button size="sm" variant="primary" disabled={idx === SLIDES.length - 1} onClick={() => setIdx((v) => Math.min(SLIDES.length - 1, v + 1))}>
            Next →
          </Button>
        </div>
      </div>
    </div>
  );
}
