import React, { useEffect, useState } from "react";
import { Button, StatusTag } from "@mehtama1234/signal-desk-ui";
import type { VerticalId } from "../data/startups";

export type DeckId = "platform" | "robosafe" | "finaudit" | "iot" | "medreg" | "biotrial";

interface Props {
  open: boolean;
  initialDeck?: DeckId;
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

const DECK_LABELS: { id: DeckId; label: string }[] = [
  { id: "platform", label: "Platform (10)" },
  { id: "robosafe", label: "RoboSafe (5)" },
  { id: "finaudit", label: "FinAudit (5)" },
  { id: "iot", label: "IoT QC (5)" },
  { id: "medreg", label: "MedReg (5)" },
  { id: "biotrial", label: "BioTrial (5)" }
];

const DECKS: Record<DeckId, Slide[]> = {
  platform: [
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
  ],
  robosafe: [
    {
      kicker: "ROBOSAFE · SLIDE 1 OF 5 · THE PROBLEM",
      title: "One unchecked robot firmware update can injure a worker or halt a factory line",
      bigNumber: "72 hrs",
      bigCaption: "typical manual spreadsheet check per collaborative robot firmware release",
      body: "Engineers export giant joint-torque CSV logs, eyeball peak numbers by hand, and approve software updates in chat messages with no proof of which file was tested.",
      bullets: [
        "A brief wrist push spike past 150 N is easy to miss in a 40,000-row spreadsheet.",
        "Emergency-stop latency creep past 50 ms can go unnoticed across firmware versions.",
        "Auditors ask for exact version diffs and two independent engineering sign-offs."
      ],
      jumpId: "robosafe",
      jumpLabel: "Open RoboSafe Desk"
    },
    {
      kicker: "ROBOSAFE · SLIDE 2 OF 5 · HOW IT CHECKS",
      title: "Automatic 6-joint force, speed, and E-stop check in 0.03 seconds",
      bigNumber: "150 N",
      bigCaption: "hard human-contact push wall enforced on every joint (J1 through J6)",
      body: "Drop the test bench CSV or run `signalforge gate` in CI. Every row is checked against your site's saved force, speed (250 mm/s), and stop-time (50 ms) limits.",
      bullets: [
        "Returns Exit 2 in CI if any single row breaches a safety ceiling.",
        "Highlights the exact joint on an interactive 6-axis cutaway diagram.",
        "Shows a clean side-by-side firmware diff against the last known-good build."
      ],
      jumpId: "robosafe",
      jumpLabel: "Test RoboSafe Cutaway"
    },
    {
      kicker: "ROBOSAFE · SLIDE 3 OF 5 · TAMPER-PROOF LOGBOOK",
      title: "Every test run locks into an unchangeable hash-chained logbook",
      bigNumber: "SHA-256",
      bigCaption: "every new release receipt locks in the fingerprint of the run before it",
      body: "If anyone tries to edit a failed test from last month, every downstream seal breaks immediately — giving safety auditors proof they can verify independently.",
      bullets: [
        "Zero external PyPI dependencies — runs completely air-gapped on the factory floor.",
        "Exports raw chain records to JSON, CSV, and printable PDF in one click.",
        "Fires signed HMAC-SHA256 webhooks to Slack or PLC gates on any breach."
      ]
    },
    {
      kicker: "ROBOSAFE · SLIDE 4 OF 5 · TWO-PERSON SIGN-OFF",
      title: "Safety Engineer and Floor Lead both stamp before the PDF unlocks",
      bigNumber: "403 Block",
      bigCaption: "server hard-blocks the same person from stamping both release roles",
      body: "The computer checks the telemetry math; two real named humans still decide whether the robot ships. Both names and the SHA-256 seal print directly onto the release PDF.",
      bullets: [
        "Release button stays locked while any joint breach is active.",
        "Live miniature PDF preview updates as each specialist stamps their circle.",
        "Clear boundary note: physical floor inspection still belongs to licensed engineers."
      ]
    },
    {
      kicker: "ROBOSAFE · SLIDE 5 OF 5 · 21-DAY PILOT",
      title: "Cut release prep from 72 hours to 4 hours in three weeks",
      bigNumber: "94% cut",
      bigCaption: "in manual spreadsheet prep per firmware update (1,600+ hrs/yr freed at 2 releases/mo)",
      body: "Start with one real robot bench CSV in Week 1, run side-by-side with your current spreadsheet in Week 2, and print your first two-person signed PDF in Week 3.",
      bullets: [
        "Open Core CLI is $0 forever for local bench testing.",
        "Single-Site Guided Pilot is $1,800/mo for up to 25 engineers.",
        "No lock-in: every record exports to plain JSON, CSV, and PDF."
      ],
      jumpId: "robosafe",
      jumpLabel: "Launch RoboSafe Now"
    }
  ],
  finaudit: [
    {
      kicker: "FINAUDIT · SLIDE 1 OF 5 · THE PROBLEM",
      title: "A single one-cent mismatch can stall quarter-end close for days",
      bigNumber: "240 hrs",
      bigCaption: "typical manual team effort reconciling sub-ledgers, bank wires, and sign-offs",
      body: "Accounting teams chase rounding gaps across emailed spreadsheets and struggle to show external auditors which exact file matched which bank statement.",
      bullets: [
        "Tiny $0.01 wire gaps hide inside thousands of rows until the final week of close.",
        "Approval emails scatter across inboxes instead of tying to one locked packet.",
        "Auditors re-test work when they cannot verify the underlying file fingerprint."
      ],
      jumpId: "finaudit",
      jumpLabel: "Open FinAudit Desk"
    },
    {
      kicker: "FINAUDIT · SLIDE 2 OF 5 · EXACT CENT MATCH",
      title: "Automatic penny-for-penny ledger vs. bank reconciliation",
      bigNumber: "$0.00",
      bigCaption: "zero tolerance for unexplained gaps — even -$0.01 halts close immediately",
      body: "FinAudit compares every sub-ledger row against bank settlement records deterministically and pinpoints the exact transaction ID causing any variance.",
      bullets: [
        "Flags missing wires, duplicate entries, and penny rounding gaps in under 50 ms.",
        "Visual cause bar breaks down total balance matched vs. open variances.",
        "Never uses AI guessing on accounting math — 100% deterministic rules."
      ]
    },
    {
      kicker: "FINAUDIT · SLIDE 3 OF 5 · FOUR-DESK CONTROL",
      title: "Four area sign-offs rolled into one clean close ladder",
      bigNumber: "4 desks",
      bigCaption: "Cash · Revenue · Taxes · Final Close tracked on one shared board",
      body: "Controllers see exactly which area is verified, which is waiting on a reviewer, and whether any unresolved cent variance is blocking final close.",
      bullets: [
        "Blocks self-approval automatically at the server layer (HTTP 403).",
        "Links every desk sign-off to the exact SHA-256 hash of the reconciled file.",
        "Eliminates last-minute status-chasing meetings."
      ]
    },
    {
      kicker: "FINAUDIT · SLIDE 4 OF 5 · AUDITOR EVIDENCE PACKET",
      title: "Hand external auditors one locked, self-proving PDF folder",
      bigNumber: "100%",
      bigCaption: "first-try auditor packet acceptance when file hashes and dual sign-offs match",
      body: "Every quarter close produces a printable PDF certificate plus raw JSON and CSV chain exports so external CPAs can verify the entire trail in minutes.",
      bullets: [
        "Proves no row was silently edited after close.",
        "Multi-company Postgres 16 RLS keeps every client entity strictly isolated.",
        "Clear scope: licensed CPAs still hold final statutory sign-off."
      ]
    },
    {
      kicker: "FINAUDIT · SLIDE 5 OF 5 · 21-DAY PILOT",
      title: "Run FinAudit side by side on your next monthly close",
      bigNumber: "93% cut",
      bigCaption: "in manual spreadsheet reconciliation hours (240 hrs → 18 hrs per cycle)",
      body: "Drop one historical close CSV in Week 1 to verify penny-level accuracy, run live in Week 2, and hand a locked packet to your reviewers in Week 3.",
      bullets: [
        "Works offline or inside your isolated Postgres 16 cloud.",
        "Single-Site Pilot: $1,800/mo · Full Platform: $4,500/mo.",
        "Full JSON/CSV/PDF portability with zero vendor lock-in."
      ],
      jumpId: "finaudit",
      jumpLabel: "Launch FinAudit Desk"
    }
  ],
  iot: [
    {
      kicker: "IOT QC · SLIDE 1 OF 5 · THE PROBLEM",
      title: "One drifting room sensor quietly ruins an entire day of cold-room data",
      bigNumber: "8 hrs",
      bigCaption: "wasted investigating bad dashboards when a single sensor drifts out of band",
      body: "Cold rooms, greenhouses, and cleanrooms rely on dozens of small sensors. Without automatic drift checks, one bad box poisons averages and triggers false alarms.",
      bullets: [
        "Drifting temperature or humidity units blend into room averages until spoilage hits.",
        "Operators take the whole room offline because they cannot isolate one bad node.",
        "Maintenance logs rarely tie recalibration back to the exact hour drift began."
      ],
      jumpId: "iot",
      jumpLabel: "Open IoT QC Desk"
    },
    {
      kicker: "IOT QC · SLIDE 2 OF 5 · INSTANT QUARANTINE",
      title: "Pause the one drifting unit while the rest of the room stays live",
      bigNumber: "2.0%",
      bigCaption: "maximum allowed drift before a sensor is paused automatically",
      body: "IoT QC maps all room sensors live, highlights the exact drifting box (e.g., NODE-02), and pauses it with clean hatching while keeping the other 5 healthy sensors online.",
      bullets: [
        "Checks every sensor reading in 20 milliseconds with zero cloud latency.",
        "Visual Bullet chart compares every node against the exact 2.0% drift wall.",
        "24-hour HeatGrid distinguishes normal hours from hatched paused hours honestly."
      ]
    },
    {
      kicker: "IOT QC · SLIDE 3 OF 5 · HONEST TRACKING",
      title: "Never fake a paused sensor as zero — show hatched gaps honestly",
      bigNumber: "0 fake 0s",
      bigCaption: "paused and maintenance hours render hatched so compliance teams see the truth",
      body: "Regulated cold chains fail audits when dashboards backfill missing readings with zeros. IoT QC records every quarantine start, technician fix, and return-to-service timestamp.",
      bullets: [
        "Every quarantine and recalibration event seals into the SHA-256 logbook.",
        "Fires signed HMAC-SHA256 webhooks to Slack or facility maintenance teams.",
        "Exports raw CSV and JSON evidence for quality managers."
      ]
    },
    {
      kicker: "IOT QC · SLIDE 4 OF 5 · AIR-GAP READY",
      title: "Runs right on a site edge box with zero external packages",
      bigNumber: "0 deps",
      bigCaption: "Python standard library only — keeps working even when internet drops",
      body: "Factory floors and remote cold storage sites cannot rely on fragile cloud connections. IoT QC runs locally on a lightweight server and syncs locked receipts when ready.",
      bullets: [
        "Non-root multi-stage Docker container ready for edge or Kubernetes.",
        "Two-person sign-off required before returning a quarantined sensor to production.",
        "Clear boundary: physical probe recalibration still happens on-site."
      ]
    },
    {
      kicker: "IOT QC · SLIDE 5 OF 5 · 21-DAY PILOT",
      title: "Spot drift in seconds instead of hours across your entire facility",
      bigNumber: "97% cut",
      bigCaption: "in manual sensor troubleshooting time (8 hrs → 0.2 hrs per incident)",
      body: "Connect one room's CSV export in Week 1, test live quarantine workflows in Week 2, and hand a clean 24-hour audit packet to quality ops in Week 3.",
      bullets: [
        "Free $0 Open Core CLI for local sensor file testing.",
        "Single-Site Guided Pilot: $1,800/mo · Multi-Site Platform: $4,500/mo.",
        "Zero lock-in — export all sensor history anytime."
      ],
      jumpId: "iot",
      jumpLabel: "Launch IoT QC Desk"
    }
  ],
  medreg: [
    {
      kicker: "MEDREG · SLIDE 1 OF 5 · THE PROBLEM",
      title: "Preparing a medical wearable safety folder takes weeks of manual cross-checking",
      bigNumber: "160 hrs",
      bigCaption: "typical manual effort assembling thermal, leakage, and requirement traces",
      body: "Medical device teams must prove a skin-contact patch never overheats or leaks stray current. Copy-pasting lab traces into submission binders invites costly FDA delays.",
      bullets: [
        "A single probe crossing 41.0 °C invalidates the entire thermal safety claim.",
        "Requirement traceability breaks whenever firmware revisions change.",
        "Tools often overclaim 'FDA ready' instead of clearly stating human review boundaries."
      ],
      jumpId: "medreg",
      jumpLabel: "Open MedReg Desk"
    },
    {
      kicker: "MEDREG · SLIDE 2 OF 5 · LIVE PATCH INSPECTION",
      title: "Clickable wearable cutaway + live thermal & leakage gate",
      bigNumber: "41.0 °C",
      bigCaption: "strict skin-contact heat ceiling checked across every patch probe",
      body: "Engineers inspect the heater, battery, and skin-contact probes directly on the patch diagram, check stray current (<10 µA), and immediately lock the filing folder on any breach.",
      bullets: [
        "All thermal probes plot on one pure-unit °C Bullet chart.",
        "Interactive live heat trace shows exact margin below the 41.0 °C ceiling.",
        "Locks the 510(k) submission binder automatically if any limit is crossed."
      ]
    },
    {
      kicker: "MEDREG · SLIDE 3 OF 5 · HONEST SCOPE RINGS",
      title: "Crystal-clear separation between automated math and FDA clearance",
      bigNumber: "3 rings",
      bigCaption: "Computer Checked → Quality Lead Reviewed → Formal Notified Body / FDA",
      body: "MedReg never pretends software replaces regulatory sign-off. Nested scope rings show auditors exactly what the computer verified and where licensed human judgment begins.",
      bullets: [
        "Every lab run chains its SHA-256 fingerprint into an immutable logbook.",
        "Blocks self-approval between R&D Engineer and Quality Lead (HTTP 403).",
        "Prints a clean, verifiable PDF evidence folder ready for lab assessors."
      ]
    },
    {
      kicker: "MEDREG · SLIDE 4 OF 5 · CI/CD LAB GATE",
      title: "Hook lab bench traces straight into automated builds",
      bigNumber: "Exit 2",
      bigCaption: "halts firmware promotion automatically if a bench trace fails safety limits",
      body: "Run `signalforge gate --vertical medreg` after every overnight hardware-in-the-loop run. Passing runs seal automatically; failing runs fire signed alerts.",
      bullets: [
        "Zero external PyPI dependencies — easy to validate under medical QMS rules.",
        "Generates JUnit XML for CI plus printable PDF packets for design history files.",
        "Exports raw JSON and CSV chain records anytime."
      ]
    },
    {
      kicker: "MEDREG · SLIDE 5 OF 5 · 21-DAY PILOT",
      title: "Cut lab safety binder prep from 160 hours to 15 hours",
      bigNumber: "91% cut",
      bigCaption: "in manual verification folder assembly per hardware revision",
      body: "Test one real lab thermal CSV in Week 1, calibrate site cutoffs in Week 2, and generate your first two-person signed design-history packet in Week 3.",
      bullets: [
        "Runs completely offline inside your lab network.",
        "Single-Site Pilot: $1,800/mo · Full Platform: $4,500/mo.",
        "Zero lock-in — standard PDF, JSON, and CSV outputs."
      ],
      jumpId: "medreg",
      jumpLabel: "Launch MedReg Desk"
    }
  ],
  biotrial: [
    {
      kicker: "BIOTRIAL · SLIDE 1 OF 5 · THE PROBLEM",
      title: "One accidental patient name in a study CSV creates an instant privacy incident",
      bigNumber: "56 hrs",
      bigCaption: "spent manually scrubbing clinical site exports and checking privacy checklists",
      body: "Clinical coordinators export patient tables across multiple trial sites. Scrubbing names, birthdays, emails, and SSNs by hand in spreadsheets is slow and dangerously error-prone.",
      bullets: [
        "One missed column containing `subject_name` or DOB violates study privacy rules.",
        "Uploading raw files to a cloud scrubber already exposes private data in transit.",
        "Sponsors need proof that zero identifying bytes ever left the clinic."
      ],
      jumpId: "biotrial",
      jumpLabel: "Open BioTrial Desk"
    },
    {
      kicker: "BIOTRIAL · SLIDE 2 OF 5 · ZERO-PHI BROWSER WALL",
      title: "Scrub private patient fields locally in the browser before upload",
      bigNumber: "0 bytes",
      bigCaption: "of real patient names, birthdays, emails, or SSNs ever reach the server",
      body: "BioTrial strips identifying fields right inside the coordinator's browser, swaps them for clean study codes (like `SUBJ-0419`), and backs it up with a second server-side block.",
      bullets: [
        "Interactive live scrubber lets coordinators verify every scrubbed row before sending.",
        "Server automatically rejects any accidentally un-scrubbed file with a hard block.",
        "3-stage privacy wall diagram shows exactly where private data stops."
      ]
    },
    {
      kicker: "BIOTRIAL · SLIDE 3 OF 5 · COHORT & SITE READINESS",
      title: "Track every enrolled patient and site milestone on one clean board",
      bigNumber: "100%",
      bigCaption: "of exported study rows verified de-identified and sealed before sponsor handoff",
      body: "Unit-square cohort visuals and a milestone dot timeline let Principal Investigators see study readiness at a glance without ever exposing patient identities.",
      bullets: [
        "Each clean export chains its SHA-256 fingerprint into the site logbook.",
        "Blocks self-approval between Study Coordinator and Principal Investigator.",
        "Prints a clean privacy & de-identification certificate PDF in one click."
      ]
    },
    {
      kicker: "BIOTRIAL · SLIDE 4 OF 5 · MULTI-SITE ISOLATION",
      title: "Strict database isolation between trial sponsors and sites",
      bigNumber: "RLS ON",
      bigCaption: "Postgres 16 Row-Level Security guarantees Site A never sees Site B's files",
      body: "Built on the same zero-dependency core engine with verified non-superuser database policies, non-root containers, and full JSON/CSV audit portability.",
      bullets: [
        "0 external PyPI packages to audit under clinical IT security reviews.",
        "Runs completely offline inside a hospital network or isolated cloud.",
        "Clear boundary: IRB approval and clinical oversight remain with licensed PIs."
      ]
    },
    {
      kicker: "BIOTRIAL · SLIDE 5 OF 5 · 21-DAY PILOT",
      title: "Cut clinical export prep from 56 hours to 4 hours with zero privacy leaks",
      bigNumber: "93% cut",
      bigCaption: "in manual study export scrubbing and privacy documentation time",
      body: "Test the live browser scrubber with synthetic data in Week 1, configure your site's field rules in Week 2, and print your first dual-signed privacy packet in Week 3.",
      bullets: [
        "Free $0 Open Core CLI for local de-identification checks.",
        "Single-Site Pilot: $1,800/mo · Multi-Site Platform: $4,500/mo.",
        "Zero lock-in — export all clean datasets and certificates anytime."
      ],
      jumpId: "biotrial",
      jumpLabel: "Launch BioTrial Desk"
    }
  ]
};

export function ExecutiveDeckModal({ open, initialDeck = "platform", onClose, onJumpTo }: Props) {
  const [deckId, setDeckId] = useState<DeckId>(initialDeck);
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    if (open) {
      setDeckId(initialDeck);
      setIdx(0);
    }
  }, [open, initialDeck]);

  const slides = DECKS[deckId] || DECKS.platform;

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "ArrowRight" || e.key === "PageDown") {
        e.preventDefault();
        setIdx((v) => Math.min(slides.length - 1, v + 1));
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        setIdx((v) => Math.max(0, v - 1));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose, slides.length]);

  if (!open) return null;

  const slide = slides[Math.min(idx, slides.length - 1)];

  const switchDeck = (next: DeckId) => {
    setDeckId(next);
    setIdx(0);
  };

  const printAllSlides = () => {
    const win = window.open("", "_blank");
    if (!win) {
      window.print();
      return;
    }
    const html = `<!doctype html><html><head><title>SignalForge Studio · ${deckId.toUpperCase()} Deck</title><style>
      body{font-family:Georgia,serif;color:#2b2622;background:#f3ede2;margin:0;padding:24px}
      .slide{background:#fbf7f0;border:1px solid #d8cfc0;padding:32px;margin-bottom:24px;page-break-after:always;border-radius:4px}
      .kicker{font-family:sans-serif;font-size:11px;letter-spacing:1.2px;color:#9a4a22;font-weight:700}
      h1{margin:10px 0 12px;font-size:28px;line-height:1.2}
      .num{font-size:40px;font-weight:700;color:#9a4a22;margin:12px 0 4px}
      .cap{font-family:sans-serif;font-size:13px;color:#5a5047;margin-bottom:18px}
      p{font-size:16px;line-height:1.55;max-width:680px}
      ul{padding-left:20px;line-height:1.65;font-size:15px}
    </style></head><body>${slides.map(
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
      aria-label="SignalForge plain-English slide decks"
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
          maxWidth: 860,
          width: "100%",
          padding: "20px 26px 24px",
          boxShadow: "0 20px 56px rgba(0,0,0,0.34)"
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Deck Switcher Strip (Platform + All 5 Startups) */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 14, paddingBottom: 12, borderBottom: "1px solid var(--sd-line, #d8cfc0)" }}>
          {DECK_LABELS.map((d) => {
            const active = d.id === deckId;
            return (
              <button
                key={d.id}
                type="button"
                onClick={() => switchDeck(d.id)}
                aria-pressed={active}
                style={{
                  padding: "5px 11px",
                  borderRadius: 99,
                  border: active ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                  background: active ? "var(--sd-ink, #2b2622)" : "var(--sd-sand, #ece4d5)",
                  color: active ? "var(--sd-paper, #f3ede2)" : "var(--sd-ink, #2b2622)",
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: "pointer"
                }}
              >
                {d.label}
              </button>
            );
          })}
        </div>

        {/* Top Deck Bar */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 16 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <StatusTag kind="public">{slide.kicker}</StatusTag>
            <span style={{ fontSize: 12, color: "var(--sd-muted, #5a5047)" }}>Use ← / → keys</span>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Button size="sm" variant="secondary" onClick={printAllSlides}>
              Print all {slides.length} slides
            </Button>
            <Button size="sm" variant="secondary" onClick={onClose}>
              Close (Esc)
            </Button>
          </div>
        </div>

        {/* Slide Main Content */}
        <div className="sfs-deck-grid">
          <div>
            <h2 style={{ margin: "0 0 12px", fontFamily: "var(--sd-serif)", fontSize: 27, lineHeight: 1.2 }}>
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
            <div style={{ fontFamily: "var(--sd-serif)", fontSize: 38, fontWeight: 700, lineHeight: 1.05, color: "var(--sd-rust, #9a4a22)", marginBottom: 10 }}>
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
            {slides.map((s, i) => (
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

          <Button size="sm" variant="primary" disabled={idx === slides.length - 1} onClick={() => setIdx((v) => Math.min(slides.length - 1, v + 1))}>
            Next →
          </Button>
        </div>
      </div>
    </div>
  );
}
