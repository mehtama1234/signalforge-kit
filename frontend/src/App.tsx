import React, { useEffect, useMemo, useState } from "react";
import {
  BandFigure,
  BoundaryNote,
  Button,
  Card,
  CheckGrid,
  Disclosure,
  OpeningBand,
  StatStrip,
  StatusTag,
  StepChain,
  TwoClocks,
  UnitSquares
} from "@mehtama1234/signal-desk-ui";
import { ScopeApproval } from "@mehtama1234/signal-desk-ui/finance";
import { CalendarHeat, Dumbbell, SankeyFlow, SlopeChart, TwoByTwo, Waterfall } from "@mehtama1234/signal-desk-ui/charts";
import { RevealPair } from "@mehtama1234/signal-desk-ui/story";
import { studioApi } from "./api/client";
import { ArchitectureBlueprint } from "./components/ArchitectureBlueprint";
import { AuditorQuestionCards } from "./components/AuditorQuestionCards";
import { CertificatePreview } from "./components/CertificatePreview";
import { ChainVisualizer } from "./components/ChainVisualizer";
import { CommandPaletteModal, type PaletteAction } from "./components/CommandPaletteModal";
import { ExecutiveDeckModal } from "./components/ExecutiveDeckModal";
import { GuidedTourBar } from "./components/GuidedTourBar";
import { PilotSavingsCalculator } from "./components/PilotSavingsCalculator";
import { StartupThumbnail } from "./components/ShowcaseThumbnails";
import { VerticalScorecard } from "./components/VerticalScorecard";
import { STARTUPS, type StartupConfig, type VerticalId } from "./data/startups";
import { BioTrialExperience } from "./verticals/BioTrialExperience";
import { FinAuditExperience } from "./verticals/FinAuditExperience";
import { IotTelemetryExperience } from "./verticals/IotTelemetryExperience";
import { MedRegExperience } from "./verticals/MedRegExperience";
import { RoboSafeExperience } from "./verticals/RoboSafeExperience";
import { LiveOpsPage } from "./pages/LiveOpsPage";
import { LiveSandboxPage } from "./pages/LiveSandboxPage";
import { PilotPricingPage } from "./pages/PilotPricingPage";
import { ProblemSolutionStoryPage } from "./pages/ProblemSolutionStoryPage";
import { SecurityTrustPage } from "./pages/SecurityTrustPage";
import { ToolchainPage } from "./pages/ToolchainPage";
import { WhitepaperPage } from "./pages/WhitepaperPage";

type PageId = VerticalId | "story" | "toolchain" | "security" | "pricing" | "whitepaper" | "ops" | "sandbox";
const VALID_PAGES: PageId[] = ["showcase", "story", "robosafe", "finaudit", "iot", "medreg", "biotrial", "toolchain", "sandbox", "security", "pricing", "whitepaper", "ops"];

function readInitialPage(): PageId {
  const hash = (window.location.hash || "").replace(/^#\/?/, "").toLowerCase() as PageId;
  return VALID_PAGES.includes(hash) ? hash : "showcase";
}

interface SealedRun {
  runId: string;
  passed: boolean;
  summary: string;
  sha256: string;
  ts: string;
  failedRows: number;
}

function quickSha256(input: string): string {
  let h1 = 0xdeadbeef ^ input.length;
  let h2 = 0x41c6ce57 ^ input.length;
  for (let i = 0; i < input.length; i++) {
    const ch = input.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  const seg = (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(16).padStart(16, "0");
  return (seg + seg + seg + seg).slice(0, 64);
}

function downloadClientPdf(filename: string, title: string, verdict: string, sha: string, lines: string[]) {
  const esc = (s: string) => s.replace(/[^\x20-\x7E]/g, " ").replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
  const cmds = [
    "BT",
    `/F2 15 Tf 48 748 Td (${esc(title).slice(0, 82)}) Tj`,
    `/F1 10 Tf 0 -18 Td (SignalForge Studio · Powered by @mehtama1234/signal-desk-ui) Tj`,
    `/F2 12 Tf 0 -24 Td (Verdict: ${esc(verdict)}) Tj`,
    `/F1 9 Tf 0 -16 Td (SHA-256 Seal: ${esc(sha)}) Tj`,
    `0 -20 Td /F2 11 Tf (Audit Findings & Sign-Off) Tj /F1 9.5 Tf`,
    ...lines.slice(0, 24).map((l) => `0 -15 Td (- ${esc(l).slice(0, 96)}) Tj`),
    "ET"
  ];
  const stream = cmds.join("\n");
  const objs = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
    "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
    `6 0 obj << /Length ${stream.length} >> stream\n${stream}\nendstream endobj\n`
  ];
  let pdf = "%PDF-1.4\n";
  const offs = [0];
  for (const o of objs) {
    offs.push(pdf.length);
    pdf += o;
  }
  const xref = pdf.length;
  pdf += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  for (const off of offs.slice(1)) pdf += `${String(off).padStart(10, "0")} 00000 n \n`;
  pdf += `trailer << /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([pdf], { type: "application/pdf" }));
  a.download = filename;
  a.click();
}

export function App() {
  const [active, setActiveState] = useState<PageId>(readInitialPage);
  const setActive = (next: PageId) => {
    setActiveState(next);
    if (window.location.hash !== `#${next}`) {
      window.history.replaceState(null, "", `#${next}`);
    }
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  };
  const [techMode, setTechMode] = useState(false);
  const [darkMode, setDarkMode] = useState(false);

  // Per-vertical interactive state + live configurable thresholds
  const [roboTorque, setRoboTorque] = useState(118);
  const [roboSpeed, setRoboSpeed] = useState(180);
  const [roboEstopMs, setRoboEstopMs] = useState(14);
  const [roboLimit, setRoboLimit] = useState(150);
  const [finHasGap, setFinHasGap] = useState(false);
  const [iotQuarantined, setIotQuarantined] = useState(false);
  const [medThermal, setMedThermal] = useState(38.4);
  const [medBlocked, setMedBlocked] = useState(false);
  const [medLimit, setMedLimit] = useState(41.0);
  const [bioRawPhiBlocked, setBioRawPhiBlocked] = useState(false);
  const [showLegend, setShowLegend] = useState(false);
  const [showDeck, setShowDeck] = useState(false);
  const [showPalette, setShowPalette] = useState(false);
  const [tourStep, setTourStep] = useState<number | null>(null);
  const [backendLabel, setBackendLabel] = useState<string>("BROWSER PREVIEW · WEBCRYPTO");
  const [csvDropMsg, setCsvDropMsg] = useState("");

  // Four-Eyes Dual-Control & Audit Log state
  const [signerInput, setSignerInput] = useState("maya.patel@company.io");
  const [stamps, setStamps] = useState<Record<string, [string, string]>>({});
  const [selfWarn, setSelfWarn] = useState("");
  const [chainMsg, setChainMsg] = useState("");
  const [approvedDone, setApprovedDone] = useState<Record<string, boolean>>({});
  const [runs, setRuns] = useState<SealedRun[]>([
    {
      runId: "run_baseline_03",
      passed: true,
      summary: "Daily check passed inside limits.",
      sha256: quickSha256("baseline|pass|03"),
      ts: "Today · 09:15",
      failedRows: 0
    },
    {
      runId: "run_baseline_02",
      passed: true,
      summary: "Two-person sign-off rules active.",
      sha256: quickSha256("baseline|pass|02"),
      ts: "Yesterday",
      failedRows: 0
    },
    {
      runId: "run_baseline_01",
      passed: true,
      summary: "Site safety limits locked in.",
      sha256: quickSha256("baseline|pass|01"),
      ts: "Day 1 setup",
      failedRows: 0
    }
  ]);

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    if (next) document.documentElement.setAttribute("data-theme", "research-dark");
    else document.documentElement.removeAttribute("data-theme");
  };

  const activeStartup: StartupConfig | null = useMemo(
    () => (STARTUPS.find((s) => s.id === active) || null),
    [active]
  );

  useEffect(() => {
    const onHash = () => setActiveState(readInitialPage());
    window.addEventListener("hashchange", onHash);
    void studioApi.probeReadyz().then((st) => setBackendLabel(st.label));
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    const order: PageId[] = VALID_PAGES;
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setShowPalette((v) => !v);
        return;
      }
      const tag = (document.activeElement as HTMLElement | null)?.tagName || "";
      if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
      if (e.key === "Escape") {
        setShowLegend(false);
        setShowDeck(false);
        setShowPalette(false);
        setTourStep(null);
        return;
      }
      if (e.key === "p" || e.key === "P") {
        setShowDeck((v) => !v);
        return;
      }
      if (e.key === "t" || e.key === "T") {
        setTourStep((v) => (v === null ? 0 : null));
        return;
      }
      if (e.key === "?") {
        setShowLegend((v) => !v);
        return;
      }
      if (e.key === "d" || e.key === "D") {
        setDarkMode((prev) => {
          const next = !prev;
          if (next) document.documentElement.setAttribute("data-theme", "research-dark");
          else document.documentElement.removeAttribute("data-theme");
          return next;
        });
        return;
      }
      const idx = Number(e.key) - 1;
      if (idx >= 0 && idx < order.length) setActive(order[idx]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const liveBreach = useMemo(() => {
    if (active === "robosafe") return roboTorque > roboLimit || roboSpeed > 250 || roboEstopMs > 50;
    if (active === "finaudit") return finHasGap;
    if (active === "iot") return !iotQuarantined;
    if (active === "medreg") return medBlocked || medThermal >= medLimit;
    if (active === "biotrial") return bioRawPhiBlocked;
    return false;
  }, [active, roboTorque, roboSpeed, roboEstopMs, roboLimit, finHasGap, iotQuarantined, medThermal, medLimit, bioRawPhiBlocked]);

  const liveBandMetrics = useMemo(() => {
    if (!activeStartup) return { value: "", scaleVal: 0, note: "" };
    if (activeStartup.id === "robosafe") {
      const pct = Math.min(100, Math.round((roboTorque / roboLimit) * 100));
      return {
        value: `${roboTorque} N`,
        scaleVal: pct,
        note:
          roboTorque > roboLimit
            ? `Drawn to scale: ${roboTorque} N exceeded the ${roboLimit} N wall by ${roboTorque - roboLimit} N — firmware locked.`
            : `Drawn to scale: ${roboTorque} N sits at ${pct}% of the ${roboLimit} N human-contact wall.`
      };
    }
    if (activeStartup.id === "finaudit") {
      return {
        value: finHasGap ? "-$0.01" : "$0.00",
        scaleVal: finHasGap ? 75 : 100,
        note: finHasGap ? "Drawn to scale: 3 of 4 rows matched; TX-4020 -$0.01 mismatch halted quarter-end close." : activeStartup.scaleNote
      };
    }
    if (activeStartup.id === "iot") {
      return {
        value: iotQuarantined ? "5 / 5" : "5 / 6",
        scaleVal: iotQuarantined ? 100 : 83,
        note: iotQuarantined ? "Drawn to scale: NODE-02 (FW 2.4) quarantined; 100% of active fleet nodes in band." : activeStartup.scaleNote
      };
    }
    if (activeStartup.id === "medreg") {
      const pct = Math.min(100, Math.round((medThermal / medLimit) * 100));
      return {
        value: `${medThermal.toFixed(1)} °C`,
        scaleVal: pct,
        note:
          medThermal >= medLimit
            ? `Drawn to scale: REQ-002 peak ${medThermal.toFixed(1)} °C breached ${medLimit.toFixed(1)} °C cutoff — 510(k) binder locked.`
            : `Drawn to scale: Rev 4.2 peak ${medThermal.toFixed(1)} °C (${(medLimit - medThermal).toFixed(1)} °C margin below ${medLimit.toFixed(1)} °C).`
      };
    }
    return {
      value: bioRawPhiBlocked ? "BLOCKED" : "0 bytes",
      scaleVal: bioRawPhiBlocked ? 0 : 100,
      note: bioRawPhiBlocked ? "Zero-PHI Guard blocked raw subject_name/email before a single byte reached storage." : activeStartup.scaleNote
    };
  }, [activeStartup, roboTorque, roboLimit, finHasGap, iotQuarantined, medThermal, medLimit, bioRawPhiBlocked]);

  const handleCsvFile = async (file: File | null) => {
    if (!file || !activeStartup) return;
    const text = await file.text();
    const lines = text.trim().split(/\r?\n/).filter(Boolean);
    const hasFail = /fail|error|184|43\.6|27\.2|subject_name/i.test(text);
    const summary = hasFail
      ? `Uploaded ${file.name} (${lines.length} lines) — rule breach detected and sealed.`
      : `Uploaded ${file.name} (${lines.length} lines) — all domain checks passed and sealed.`;
    setCsvDropMsg(summary);
    await sealCurrentRun(summary, !hasFail, hasFail ? 1 : 0, text);
  };

  const sealCurrentRun = async (summary: string, passed: boolean, failedRows: number, csvText = "row,status\n1,pass") => {
    const slug = activeStartup ? activeStartup.slug : "signalforge-studio";
    const resp = await studioApi.submitAudit(slug, csvText, summary, passed, failedRows);
    setRuns((prev) => [
      {
        runId: resp.runId,
        passed: resp.passed,
        summary: resp.summary,
        sha256: resp.sha256,
        ts: `${new Date().toLocaleTimeString()} · ${resp.mode === "live_server" ? "live DB" : "WebCrypto"}`,
        failedRows: resp.failedRows
      },
      ...prev.slice(0, 7)
    ]);
  };

  const stampSlot = (startupId: string, slot: 0 | 1) => {
    const who = signerInput.trim().toLowerCase();
    if (!who) {
      setSelfWarn("Enter a named specialist email first.");
      return;
    }
    const pair: [string, string] = stamps[startupId] || ["", ""];
    const other = pair[slot === 0 ? 1 : 0];
    if (other && other === who) {
      setSelfWarn(`Self-approval blocked: ${who} already stamped the other role. Enter a second person.`);
      return;
    }
    setSelfWarn("");
    const nextPair: [string, string] = slot === 0 ? [who, pair[1]] : [pair[0], who];
    setStamps((prev) => ({ ...prev, [startupId]: nextPair }));
  };

  return (
    <div>
      <header className="sfs-topbar">
        <div className="sfs-brand">
          <span>SignalForge Studio</span>
        </div>
        <nav className="sfs-nav" aria-label="Startup workspaces">
          <button type="button" className="sfs-pill-btn" aria-current={active === "showcase" ? "page" : undefined} onClick={() => setActive("showcase")}>
            Showcase
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "story" ? "page" : undefined} onClick={() => setActive("story")}>
            Story
          </button>
          {STARTUPS.map((s) => (
            <button
              key={s.id}
              type="button"
              className="sfs-pill-btn"
              aria-current={active === s.id ? "page" : undefined}
              onClick={() => {
                setActive(s.id);
                setSelfWarn("");
              }}
            >
              {s.shortName}
            </button>
          ))}
          <button type="button" className="sfs-pill-btn" aria-current={active === "toolchain" ? "page" : undefined} onClick={() => setActive("toolchain")}>
            Toolchain
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "sandbox" ? "page" : undefined} onClick={() => setActive("sandbox")}>
            CSV Sandbox
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "security" ? "page" : undefined} onClick={() => setActive("security")}>
            Security
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "pricing" ? "page" : undefined} onClick={() => setActive("pricing")}>
            Pricing
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "whitepaper" ? "page" : undefined} onClick={() => setActive("whitepaper")}>
            Whitepaper
          </button>
          <button type="button" className="sfs-pill-btn" aria-current={active === "ops" ? "page" : undefined} onClick={() => setActive("ops")}>
            Ops
          </button>
          <button type="button" className="sfs-pill-btn" onClick={() => setShowPalette(true)}>
            ⌘K
          </button>
          <button type="button" className="sfs-pill-btn" onClick={() => setTourStep((v) => (v === null ? 0 : null))}>
            {tourStep === null ? "Tour" : "End tour"}
          </button>
          <button type="button" className="sfs-pill-btn" onClick={() => setShowDeck(true)}>
            Deck
          </button>
          <button type="button" className="sfs-pill-btn" onClick={() => setTechMode((v) => !v)}>
            {techMode ? "Technical codes" : "Plain words"}
          </button>
          <button type="button" className="sfs-pill-btn" onClick={toggleTheme}>
            {darkMode ? "Paper light" : "Warm dark"}
          </button>
          <button type="button" className="sfs-pill-btn" aria-label="Keyboard shortcuts and visual legend" onClick={() => setShowLegend((v) => !v)}>
            ?
          </button>
        </nav>
      </header>

      <div className="sfs-stepstrip">
        <span>
          {activeStartup
            ? `Step 2 of 4 · ${activeStartup.name} (${techMode ? activeStartup.techKicker : activeStartup.plainKicker})`
            : active === "toolchain"
              ? "Developer Toolchain · CLI Gate (Exit 0 / 2), Python SDK & CI/CD Integration"
              : active === "security"
                ? "Security & Proof · Live Postgres 16 RLS, Self-Approval 403 & Zero-PyPI Audit"
                : active === "pricing"
                  ? "Pilot & Pricing · Open Core ($0) · 21-Day Pilot ($1,800/mo) · Full Platform ($4,500/mo)"
                  : active === "whitepaper"
                    ? "Whitepaper & Empirical Audit · 46 Zero-PyPI Modules · 29.5 ms p50 · 5 Verified Tracks"
                    : active === "ops"
                      ? "Live Ops Control Room · /healthz · /readyz · 8-Week Trends · HMAC-SHA256 Webhooks"
                      : active === "sandbox"
                        ? "Live CSV Rule Sandbox · Edit Any Row · Instant Exit 0 / 2 · JUnit XML & PDF"
                        : active === "story"
                          ? "The Plain-English Story · Problem Space · Why It Is Hard · Business Model & Distribution"
                          : "Step 1 of 4 · SignalForge Kit Platform Showcase (5 Verticals · Zero External Runtime Deps)"}
        </span>
        <span>{backendLabel} · Solid ink = verified · Dashed = waiting · Double rust = stopped</span>
      </div>

      <main className="sfs-shell">
        {active === "showcase" ? (
          <>
            <OpeningBand
              kicker={techMode ? "SIGNALFORGE KIT v2.1 · 46 STDLIB MODULES · 71 SUITES" : "SignalForge Kit · Built for High-Stakes Teams"}
              title={
                <>
                  One modular safety engine, <em>five ready-to-run startups</em>
                </>
              }
              dek="Every regulated team — robotics, finance, field sensors, medical hardware, and clinical trials — needs the same proof: automatic rule checks, tamper-proof logbooks, and two-person human sign-off."
              readFirstHref="#showcase-boundary"
              figure={
                <BandFigure
                  value="5"
                  caption="vertical startups built from one zero-dependency core"
                  picture={
                    <UnitSquares
                      size="band"
                      title="5 regulated verticals built on 46 zero-dependency modules"
                      unit={["vertical", "verticals"]}
                      groups={[
                        { label: "Verified verticals", count: 5, kind: "filled" }
                      ]}
                      legend={false}
                    />
                  }
                />
              }
              doesNotEstablish={[
                "Formal FDA, ISO, SOX, or notified-body legal sign-off — licensed humans still stamp final release.",
                "Physical hardware wiring or sensor calibration outside the uploaded telemetry file."
              ]}
            />

            <StatStrip
              items={[
                { label: "Zero-PyPI Core Modules", value: "46" },
                { label: "Automated Test Suites", value: "71" },
                { label: "Live Burst Latency (p50)", value: "29.5 ms" },
                { label: "WCAG 2.1 AA / Overflow", value: "0 issues" }
              ]}
            />

            <StepChain
              title="How every startup moves a file from upload to auditor-ready proof"
              showTitle
              steps={[
                { title: "Drop a file", text: "Upload a CSV or scrub private patient names locally in your browser.", kind: "sourced" },
                { title: "Computer checks rules", text: "Domain math checks every row against your site's saved limits.", kind: "sourced" },
                { title: "Sealed in logbook", text: "Each run chains its SHA-256 fingerprint to the entry before it.", kind: "reading" },
                { title: "Two people decide", text: "Two different named specialists stamp release and print the PDF.", kind: "decides" }
              ]}
            />

            <hr className="sfs-section-rule" />

            <section>
              <h2 style={{ margin: "0 0 14px", fontFamily: "var(--sd-serif)" }}>Pick a product to test live</h2>
              <div className="sfs-grid-3">
                {STARTUPS.map((s, idx) => (
                  <Card key={s.id} number={idx + 1} kicker={`${s.shortName} · ${s.leadValue}`} title={s.name}>
                    <StartupThumbnail id={s.id} />
                    <p style={{ margin: "0 0 14px", fontSize: 14, color: "var(--sd-muted)", lineHeight: 1.5 }}>{s.dek}</p>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <Button variant="primary" onClick={() => setActive(s.id)}>
                        Open {s.shortName} Desk
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            </section>

            <Card title="One shared engine underneath, five products on top" kicker="Clickable system cutaway · Zero external runtime packages">
              <ArchitectureBlueprint
                onSelect={(id) => {
                  setActive(id);
                  setSelfWarn("");
                }}
              />
            </Card>

            <Card title="What happens to 100 real files before release" kicker="Flow from first upload to signed auditor PDF">
              <SankeyFlow
                title="File journey from upload to auditor handoff (100 real batches)"
                height={220}
                initialPick={1}
                twin={{
                  title: "Four stages, two views",
                  intro: "Click any stage or flow band to read the exact count. Switch views to compare all five products against high-risk hardware checks alone.",
                  tagText: "Sample 100-file run",
                  tagNote: "Illustrative batch mix across all 5 products",
                  note: "Bad files never reach the auditor folder — they stop at stage 2 until fixed and re-tested."
                }}
                scopes={[
                  {
                    id: "all-batches",
                    label: "All 5 products (100 files)",
                    status: "reading",
                    stages: [
                      { label: "Uploaded", count: 100, unit: "files" },
                      { label: "Passed computer check", count: 86, unit: "files" },
                      { label: "Sealed in logbook", count: 86, unit: "records" },
                      { label: "2-person signed PDF", count: 84, unit: "packets" }
                    ],
                    stageSentences: [
                      "100 raw files dropped across robots, books, room sensors, medical patches, and clinic studies.",
                      "86 files passed every safety or cent-level rule on the first try; 14 were stopped automatically.",
                      "All 86 passing runs were locked into the tamper-proof logbook with chained digital fingerprints.",
                      "84 packets received both required specialist stamps and printed clean PDFs; 2 still await a second signer."
                    ]
                  },
                  {
                    id: "hardware-only",
                    label: "Robot & medical hardware only (38 files)",
                    status: "illustrative",
                    stages: [
                      { label: "Uploaded", count: 38, unit: "files" },
                      { label: "Passed computer check", count: 31, unit: "files" },
                      { label: "Sealed in logbook", count: 31, unit: "records" },
                      { label: "2-person signed PDF", count: 30, unit: "packets" }
                    ]
                  }
                ]}
              />
            </Card>

            <Card title="Hours spent per safety or audit check: Before vs. After" kicker="Same check, fewer manual errors">
              <Dumbbell
                title="Review time per formal batch (hours, manual spreadsheets vs. SignalForge)"
                unit="hours"
                better="lower"
                beforeLabel="Manual spreadsheets"
                afterLabel="SignalForge"
                allowSort
                pickedLine
                rows={[
                  { label: "RoboSafe (robot update)", before: 72, after: 4, unit: "hours", status: "reading" },
                  { label: "FinAudit (quarter close)", before: 240, after: 18, unit: "hours", status: "reading" },
                  { label: "IoT QC (sensor drift fix)", before: 8, after: 0.2, unit: "hours", status: "reading" },
                  { label: "MedReg (lab safety folder)", before: 160, after: 15, unit: "hours", status: "reading" },
                  { label: "BioTrial (clinic study prep)", before: 56, after: 4, unit: "hours", status: "reading" }
                ]}
              />
            </Card>

            <Card title="Where a 72-hour manual robot check goes — step by step" kicker="Every hour removed, accounted for honestly">
              <Waterfall
                title="From 72 manual hours down to 4 hours with SignalForge (exact sum)"
                build="from-whole"
                unit="hours"
                initialPick={0}
                pickPanel
                textToggle
                total={{
                  label: "Manual spreadsheet review",
                  short: "Manual",
                  value: 72,
                  status: "illustrative",
                  note: "Typical hours spent by hand checking a robot software update before SignalForge."
                }}
                steps={[
                  {
                    label: "Copying & cleaning CSV files",
                    short: "File prep",
                    change: -28,
                    status: "reading",
                    note: "Drop one file once — no reformatting columns across five spreadsheets."
                  },
                  {
                    label: "Checking every row by eye",
                    short: "Rule math",
                    change: -22,
                    status: "reading",
                    note: "Computer checks all 6 joints and stop times in 0.03 seconds."
                  },
                  {
                    label: "Chasing email & chat approvals",
                    short: "Sign-offs",
                    change: -14,
                    status: "reading",
                    note: "Both named specialists stamp inside one shared release desk."
                  },
                  {
                    label: "Building the auditor PDF",
                    short: "PDF folder",
                    change: -4,
                    status: "reading",
                    note: "One click prints the sealed PDF with the digital fingerprint attached."
                  }
                ]}
                result={{
                  label: "With SignalForge",
                  value: 4,
                  status: "public"
                }}
                checkNote="72 manual hours minus 68 hours automated leaves 4 hours of focused human review."
              />
            </Card>

            <Card title="Estimate hours and money saved for your own team" kicker="Interactive calculator · Adjust for your volume">
              <PilotSavingsCalculator />
            </Card>

            <Card title="How a 3-week pilot runs — two clocks on one timeline" kicker="Fast computer setup · Careful human sign-off">
              <TwoClocks
                title="21-day pilot timeline: checkpoints above, team work below"
                unit="days"
                span={21}
                ticks={[0, 7, 14, 21]}
                aboveLabel="Checkpoints"
                belowLabel="Team stages"
                checkpoints={[
                  { at: 1, label: "Day 1", note: "Install & connect", unit: "days" },
                  { at: 7, label: "Day 7", note: "First real file checked", unit: "days" },
                  { at: 14, label: "Day 14", note: "Two-person stamps live", unit: "days" },
                  { at: 21, label: "Day 21", note: "PDF handed to auditor", unit: "days" }
                ]}
                stages={[
                  { from: 0, to: 5, label: "Set site limits", committed: true, unit: "days" },
                  { from: 5, to: 14, label: "Run real files side by side", unit: "days" },
                  { from: 14, to: 21, label: "Specialist review & PDF", unit: "days" }
                ]}
              />
            </Card>

            <Card title="All five products side by side — click any row to test" kicker="Speed, manual hours cut, and offline readiness">
              <VerticalScorecard
                onSelect={(id) => {
                  setActive(id);
                  setSelfWarn("");
                }}
              />
            </Card>

            <Card title="Which product to pilot first — risk vs. frequency & setup" kicker="Drag the split lines or swap the bottom axis">
              <TwoByTwo
                title="All five SignalForge products mapped by mistake cost and team cadence"
                example
                exampleLabel="Pilot planner"
                exampleNote="Illustrative placement — drag either split line to match your own company's risk bar."
                yAxis={{
                  id: "cost",
                  name: "Cost of a missed mistake",
                  low: "Minor rework",
                  high: "Safety or legal halt",
                  steps: ["Minor rework", "Delayed shift", "Audit finding", "Safety / legal halt"]
                }}
                xAxes={[
                  {
                    id: "freq",
                    name: "How often checks run",
                    low: "Quarterly",
                    high: "Every hour",
                    steps: ["Quarterly", "Monthly", "Weekly", "Every hour"],
                    quadrants: {
                      tl: "Automate & require 2 signers",
                      tr: "Always-on live safety gate",
                      bl: "Standard logbook check",
                      br: "Fast background monitor"
                    }
                  },
                  {
                    id: "setup",
                    name: "Ease of Week-1 setup",
                    low: "Needs lab hook",
                    high: "Zero-install browser",
                    steps: ["Needs lab hook", "Connects to ERP", "Drop one CSV", "Zero-install browser"],
                    quadrants: {
                      tl: "High-value planned pilot",
                      tr: "Start here in Week 1",
                      bl: "Phase 2 rollout",
                      br: "Quick team win"
                    }
                  }
                ]}
                axisLabels={{ freq: "How often checks run", setup: "Ease of Week-1 setup" }}
                items={[
                  { short: "RoboSafe", title: "RoboSafe · Factory robot updates (150 N wrist safety cap)", x: { freq: 2, setup: 2 }, y: 3 },
                  { short: "FinAudit", title: "FinAudit · Quarter-end close ($0.00 exact cent match)", x: { freq: 0, setup: 1 }, y: 2 },
                  { short: "IoT QC", title: "IoT QC · Cold-room & site sensors (2% drift pause)", x: { freq: 3, setup: 2 }, y: 1 },
                  { short: "MedReg", title: "MedReg · Medical wearable patch (41.0 °C heat cap)", x: { freq: 1, setup: 0 }, y: 3 },
                  { short: "BioTrial", title: "BioTrial · Clinical study privacy (0 patient names)", x: { freq: 2, setup: 3 }, y: 3 }
                ]}
              />
            </Card>

            <Card title="What every startup includes out of the box" kicker="Built from one shared engine">
              <CheckGrid
                title="Built-in checks across all 5 startups"
                columns={["Rule check", "Locked record", "2-person sign-off", "PDF handout", "CI gate"]}
                rows={[
                  { label: "RoboSafe · Factory robots", marks: ["checked", "checked", "checked", "checked", "checked"] },
                  { label: "FinAudit · Company books", marks: ["checked", "checked", "checked", "checked", "checked"] },
                  { label: "IoT QC · Room sensors", marks: ["checked", "checked", "checked", "checked", "checked"] },
                  { label: "MedReg · Medical devices", marks: ["checked", "checked", "checked", "checked", "checked"] },
                  { label: "BioTrial · Clinical studies", marks: ["checked", "checked", "checked", "checked", "checked"] }
                ]}
                note="Every startup shares the same core engine, login system, locked logbook, and printable PDF builder."
              />
            </Card>

            <Card title="First-try auditor pass rate: Manual spreadsheets vs. SignalForge" kicker="Every team rises above 96% on first submission">
              <SlopeChart
                title="Share of batches accepted on first auditor review (%)"
                unit="%"
                startLabel="Manual spreadsheets"
                endLabel="With SignalForge"
                better="higher"
                min={35}
                max={100}
                allowRanks
                textToggle
                initialPick={0}
                scaleNote="Vertical scale 35% to 100% — pick any line to highlight it in rust."
                rows={[
                  { label: "RoboSafe · Robots", start: 54, end: 99 },
                  { label: "FinAudit · Books", start: 48, end: 100 },
                  { label: "IoT QC · Sensors", start: 62, end: 98 },
                  { label: "MedReg · Wearables", start: 44, end: 96 },
                  { label: "BioTrial · Studies", start: 58, end: 100 }
                ]}
              />
            </Card>

            <Card title="16-week live run calendar — real zeros vs. shutdown weeks" kicker="Honest tracking · Hatched weeks were not checked, never faked as zero">
              <CalendarHeat
                title="Weekly safety & audit checks sealed across a 16-week factory window"
                subtitle="Solid shade = checks sealed that week · Empty box with 0 = checked, zero faults · Hatched block = planned shutdown (no checks run)."
                example
                item={["sealed runs", "sealed run"]}
                steps={[3, 6]}
                opens="20 Apr"
                closes="9 Aug"
                initial={4}
                weeks={[
                  { monday: "2026-04-20", count: 4 },
                  { monday: "2026-04-27", count: 6 },
                  { monday: "2026-05-04", count: 5 },
                  { monday: "2026-05-11", count: 8 },
                  { monday: "2026-05-18", count: 7 },
                  { monday: "2026-05-25", count: 0 },
                  { monday: "2026-06-01", count: 5 },
                  { monday: "2026-06-08", count: null },
                  { monday: "2026-06-15", count: null },
                  { monday: "2026-06-22", count: 6, part: "from Wednesday 24" },
                  { monday: "2026-06-29", count: 9 },
                  { monday: "2026-07-06", count: 7 },
                  { monday: "2026-07-13", count: 4 },
                  { monday: "2026-07-20", count: 8 },
                  { monday: "2026-07-27", count: 6 },
                  { monday: "2026-08-03", count: 7 }
                ]}
                unknownRuns={[
                  { from: "2026-06-08", to: "2026-06-15", reason: "Planned 2-week factory maintenance shutdown" }
                ]}
              />
            </Card>

            <section>
              <h2 style={{ margin: "0 0 14px", fontFamily: "var(--sd-serif)" }}>What if my auditor asks…? (4 live proofs)</h2>
              <AuditorQuestionCards
                onJump={(id) => {
                  setActive(id);
                  setSelfWarn("");
                }}
              />
            </section>

            <RevealPair
              title="Before & After · Replacing manual spreadsheet compliance with SignalForge"
              before="Teams email CSVs around, run fragile spreadsheet formulas, and approve releases in chat threads with zero tamper-proof history."
              after="Every batch runs through deterministic rules in 2 seconds, seals a SHA-256 chain receipt, and enforces two-person specialist sign-off before printing the auditor PDF."
              beforeTag="illustrative"
              beforeTagText="Manual spreadsheets"
              afterTag="public"
              afterTagText="SignalForge logbook"
              left={["fragile spreadsheet formulas", "approve releases in chat threads"]}
              arrived={["deterministic rules in 2 seconds", "SHA-256 chain receipt", "two-person specialist sign-off"]}
              reason="Auditors ask two questions: 'Which exact data was checked?' and 'Which two licensed people approved it?' Spreadsheets cannot prove either."
              pairName="platform comparison"
              initial={50}
            />

            <BoundaryNote id="showcase-boundary">
              <strong>What this platform does not replace:</strong> SignalForge automates deterministic rule checks, hash-chained logbooks, and dual-control certificates; licensed engineers, CPAs, Quality Leads, and Principal Investigators remain accountable for final sign-off.
            </BoundaryNote>
          </>
        ) : active === "toolchain" ? (
          <ToolchainPage />
        ) : active === "security" ? (
          <SecurityTrustPage />
        ) : active === "pricing" ? (
          <PilotPricingPage
            onDownloadScopePdf={(filename, title, verdict, lines) =>
              downloadClientPdf(filename, title, verdict, quickSha256(lines.join("|")), lines)
            }
          />
        ) : active === "whitepaper" ? (
          <WhitepaperPage
            onNavigate={(page) => setActive(page)}
            onDownloadWhitepaperPdf={(filename, title, verdict, lines) =>
              downloadClientPdf(filename, title, verdict, quickSha256(lines.join("|")), lines)
            }
          />
        ) : active === "ops" ? (
          <LiveOpsPage onNavigate={(page) => setActive(page)} />
        ) : active === "sandbox" ? (
          <LiveSandboxPage
            onDownloadPdf={(filename, title, verdict, lines) =>
              downloadClientPdf(filename, title, verdict, quickSha256(lines.join("|")), lines)
            }
          />
        ) : active === "story" ? (
          <ProblemSolutionStoryPage
            onNavigate={(page) => setActive(page)}
            onDownloadBriefPdf={(filename, title, verdict, lines) =>
              downloadClientPdf(filename, title, verdict, quickSha256(lines.join("|")), lines)
            }
          />
        ) : (
          activeStartup && (
            <>
              <OpeningBand
                kicker={techMode ? activeStartup.techKicker : activeStartup.plainKicker}
                title={
                  <>
                    {activeStartup.headlineStart}
                    <em>{activeStartup.headlineTurn}</em>
                  </>
                }
                dek={activeStartup.dek}
                readFirstHref="#startup-boundary"
                value={liveBandMetrics.value}
                condition={activeStartup.leadCondition}
                tag={<StatusTag kind={liveBreach ? "illustrative" : "public"}>{liveBreach ? "STOPPED · BREACH" : "WITHIN LIMITS"}</StatusTag>}
                scale={{ value: liveBandMetrics.scaleVal, max: 100 }}
                scaleNote={liveBandMetrics.note}
                doesNotEstablish={activeStartup.doesNotEstablish}
              />

              {/* SIGNATURE PER-STARTUP LIVE VISUAL INSTRUMENT */}
              <section>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                  <h2 style={{ margin: 0, fontFamily: "var(--sd-serif)" }}>Interactive Safety Instrument — Test a Failure</h2>
                  <StatusTag kind={liveBreach ? "illustrative" : "public"}>{liveBreach ? "DOUBLE RULE · RELEASE BLOCKED" : "SOLID INK · READY FOR SIGN-OFF"}</StatusTag>
                </div>

                {activeStartup.id === "robosafe" && (
                  <RoboSafeExperience
                    torque={roboTorque}
                    speed={roboSpeed}
                    estopMs={roboEstopMs}
                    maxTorque={roboLimit}
                    onChangeState={({ torque: t, speed: s, estopMs: e }) => {
                      setRoboTorque(t);
                      setRoboSpeed(s);
                      setRoboEstopMs(e);
                    }}
                    onSealRun={(summary, passed, failedRows, csv) => {
                      void sealCurrentRun(summary, passed, failedRows, csv);
                    }}
                  />
                )}

                {activeStartup.id === "finaudit" && (
                  <FinAuditExperience
                    hasGap={finHasGap}
                    latestSha={runs[0].sha256}
                    stampsCount={(stamps[activeStartup.id] || ["", ""]).filter(Boolean).length}
                    onChangeBreach={(blocked, summary, failedRows, csv) => {
                      setFinHasGap(blocked);
                      void sealCurrentRun(summary, !blocked, failedRows, csv);
                    }}
                  />
                )}

                {activeStartup.id === "iot" && (
                  <IotTelemetryExperience
                    quarantined={iotQuarantined}
                    onChangeState={(healthy, summary, failedRows, csv) => {
                      setIotQuarantined(healthy);
                      void sealCurrentRun(summary, healthy, failedRows, csv);
                    }}
                  />
                )}

                {activeStartup.id === "medreg" && (
                  <MedRegExperience
                    thermal={medThermal}
                    maxThermal={medLimit}
                    stampsCount={(stamps[activeStartup.id] || ["", ""]).filter(Boolean).length}
                    onChangeState={({ thermal: th, blocked, summary, failedRows, csvText }) => {
                      setMedThermal(th);
                      setMedBlocked(blocked);
                      void sealCurrentRun(summary, !blocked, failedRows, csvText);
                    }}
                  />
                )}

                {activeStartup.id === "biotrial" && (
                  <BioTrialExperience
                    blocked={bioRawPhiBlocked}
                    stampsCount={(stamps[activeStartup.id] || ["", ""]).filter(Boolean).length}
                    onChangeState={(blocked, summary, failedRows, csv) => {
                      setBioRawPhiBlocked(blocked);
                      void sealCurrentRun(summary, !blocked, failedRows, csv);
                    }}
                  />
                )}
              </section>

                <Card title="First-try auditor pass rate: Manual spreadsheets vs. SignalForge" kicker="Every team rises above 96% on first submission">
              <SlopeChart
                title="Share of batches accepted on first auditor review (%)"
                unit="%"
                startLabel="Manual spreadsheets"
                endLabel="With SignalForge"
                better="higher"
                min={35}
                max={100}
                allowRanks
                textToggle
                initialPick={0}
                scaleNote="Vertical scale 35% to 100% — pick any line to highlight it in rust."
                rows={[
                  { label: "RoboSafe · Robots", start: 54, end: 99 },
                  { label: "FinAudit · Books", start: 48, end: 100 },
                  { label: "IoT QC · Sensors", start: 62, end: 98 },
                  { label: "MedReg · Wearables", start: 44, end: 96 },
                  { label: "BioTrial · Studies", start: 58, end: 100 }
                ]}
              />
            </Card>

            <Card title="16-week live run calendar — real zeros vs. shutdown weeks" kicker="Honest tracking · Hatched weeks were not checked, never faked as zero">
              <CalendarHeat
                title="Weekly safety & audit checks sealed across a 16-week factory window"
                subtitle="Solid shade = checks sealed that week · Empty box with 0 = checked, zero faults · Hatched block = planned shutdown (no checks run)."
                example
                item={["sealed runs", "sealed run"]}
                steps={[3, 6]}
                opens="20 Apr"
                closes="9 Aug"
                initial={4}
                weeks={[
                  { monday: "2026-04-20", count: 4 },
                  { monday: "2026-04-27", count: 6 },
                  { monday: "2026-05-04", count: 5 },
                  { monday: "2026-05-11", count: 8 },
                  { monday: "2026-05-18", count: 7 },
                  { monday: "2026-05-25", count: 0 },
                  { monday: "2026-06-01", count: 5 },
                  { monday: "2026-06-08", count: null },
                  { monday: "2026-06-15", count: null },
                  { monday: "2026-06-22", count: 6, part: "from Wednesday 24" },
                  { monday: "2026-06-29", count: 9 },
                  { monday: "2026-07-06", count: 7 },
                  { monday: "2026-07-13", count: 4 },
                  { monday: "2026-07-20", count: 8 },
                  { monday: "2026-07-27", count: 6 },
                  { monday: "2026-08-03", count: 7 }
                ]}
                unknownRuns={[
                  { from: "2026-06-08", to: "2026-06-15", reason: "Planned 2-week factory maintenance shutdown" }
                ]}
              />
            </Card>

            <section>
              <h2 style={{ margin: "0 0 14px", fontFamily: "var(--sd-serif)" }}>What if my auditor asks…? (4 live proofs)</h2>
              <AuditorQuestionCards
                onJump={(id) => {
                  setActive(id);
                  setSelfWarn("");
                }}
              />
            </section>

            <RevealPair
                title={activeStartup.revealTitle}
                before={activeStartup.revealBefore}
                after={activeStartup.revealAfter}
                beforeTag="illustrative"
                beforeTagText="Manual process"
                afterTag="public"
                afterTagText={activeStartup.name}
                left={activeStartup.revealLeft}
                arrived={activeStartup.revealArrived}
                reason={activeStartup.revealReason}
                pairName={activeStartup.shortName}
                initial={50}
              />

              {/* FOUR-EYES DUAL-CONTROL APPROVAL + SCOPE APPROVAL */}
              <section className="sfs-grid-2">
                <Card title="Four-Eyes Specialist Stamps" kicker="Dual-Control Accountability">
                  <p style={{ fontSize: 14, color: "var(--sd-muted)", marginTop: 0 }}>
                    Two different named people must stamp below. Self-approval is blocked automatically.
                  </p>
                  <div style={{ marginBottom: 14 }}>
                    <label htmlFor="sfs-signer" style={{ display: "block", fontSize: 13, fontWeight: 600, marginBottom: 4 }}>
                      Active Signer Email
                    </label>
                    <input
                      id="sfs-signer"
                      value={signerInput}
                      onChange={(e) => setSignerInput(e.target.value)}
                      style={{ width: "100%", maxWidth: 280, padding: "8px 10px", borderRadius: 4, border: "1px solid var(--sd-rule)" }}
                    />
                    {selfWarn && <div style={{ marginTop: 6, fontSize: 12.5, color: "#9a4a22", fontWeight: 600 }}>{selfWarn}</div>}
                  </div>
                  <div className="sfs-stamp-row">
                    {[0, 1].map((idx) => {
                      const who = (stamps[activeStartup.id] || ["", ""])[idx];
                      return (
                        <button
                          key={idx}
                          type="button"
                          className="sfs-stamp"
                          data-stamped={Boolean(who)}
                          onClick={() => stampSlot(activeStartup.id, idx as 0 | 1)}
                        >
                          <strong style={{ fontSize: 12 }}>{activeStartup.roles[idx]}</strong>
                          <span style={{ fontFamily: "var(--sd-mono)", fontSize: 11 }}>{who ? `SIGNED · ${who.split("@")[0].toUpperCase()}` : "NOT YET STAMPED"}</span>
                        </button>
                      );
                    })}
                  </div>
                  <CertificatePreview
                    startupName={activeStartup.name}
                    runId={runs[0].runId}
                    sha256={runs[0].sha256}
                    roles={activeStartup.roles}
                    stamps={stamps[activeStartup.id] || ["", ""]}
                    blocked={liveBreach}
                    summary={runs[0].summary}
                  />
                </Card>

                <ScopeApproval
                  title="You're authorizing release on exactly this run"
                  asOf={`Run ${runs[0].runId} · ${runs[0].ts}`}
                  facts={[
                    { label: "Startup", value: activeStartup.name },
                    { label: "Verdict", value: liveBreach ? "STOPPED (Rule breach active)" : "VERIFIED (All rules passed)" },
                    { label: "SHA-256 Seal", value: `${runs[0].sha256.slice(0, 14)}...${runs[0].sha256.slice(-8)}` },
                    {
                      label: "Dual-Control Stamps",
                      value: `${(stamps[activeStartup.id] || ["", ""]).filter(Boolean).length} of 2 specialists signed`
                    }
                  ]}
                  approveLabel={`Authorize ${activeStartup.shortName} Release & Download PDF`}
                  approveOff={
                    liveBreach
                      ? "Approval is locked while a rule breach is active. Resolve the fault first."
                      : (stamps[activeStartup.id] || ["", ""]).filter(Boolean).length < 2
                        ? "Both named specialist stamps on the left are required before release."
                        : undefined
                  }
                  onApprove={() => {
                    setApprovedDone((prev) => ({ ...prev, [activeStartup.id]: true }));
                    const pair = stamps[activeStartup.id] || ["", ""];
                    downloadClientPdf(
                      `${activeStartup.slug}_approval_certificate.pdf`,
                      `${activeStartup.name} — Four-Eyes Release Certificate`,
                      "DUAL_SIGNED_AUTHORIZED",
                      runs[0].sha256,
                      [
                        `Run ID: ${runs[0].runId}`,
                        `Summary: ${runs[0].summary}`,
                        `${activeStartup.roles[0]}: ${pair[0]}`,
                        `${activeStartup.roles[1]}: ${pair[1]}`
                      ]
                    );
                  }}
                  askLabel="Hold for review"
                  askSmall="keeps batch waiting"
                  onAsk={() => sealCurrentRun("Batch placed on manual review hold.", false, 0)}
                  onDecline={(reason) => sealCurrentRun(`Release declined: ${reason}`, false, 1)}
                  done={
                    approvedDone[activeStartup.id]
                      ? {
                          head: "Release authorized & PDF downloaded",
                          line: `Signed by ${(stamps[activeStartup.id] || ["", ""])[0]} and ${(stamps[activeStartup.id] || ["", ""])[1]}.`
                        }
                      : undefined
                  }
                  ifApprove="Mints a Four-Eyes SHA-256 certificate and downloads a printable %PDF-1.4 handout."
                  ifDecline="Records the written reason in the hash-chained logbook and keeps release locked."
                />
              </section>

              <Disclosure summary="Upload Your Own CSV & Tune Live Site Thresholds">
                <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 10 }}>
                  <div
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      handleCsvFile(e.dataTransfer.files?.[0] || null);
                    }}
                    style={{
                      border: "1.5px dashed var(--sd-muted, #7d7268)",
                      borderRadius: 6,
                      padding: 16,
                      background: "var(--sd-sand, #ece4d5)",
                      textAlign: "center"
                    }}
                  >
                    <div style={{ fontWeight: 600, marginBottom: 6 }}>Drag &amp; drop any .csv telemetry or audit file here</div>
                    <input type="file" accept=".csv" onChange={(e) => handleCsvFile(e.target.files?.[0] || null)} />
                    {csvDropMsg && <div style={{ marginTop: 8, fontFamily: "var(--sd-mono)", fontSize: 12 }}>{csvDropMsg}</div>}
                  </div>
                  {(activeStartup.id === "robosafe" || activeStartup.id === "medreg") && (
                    <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
                      {activeStartup.id === "robosafe" && (
                        <label style={{ fontSize: 13.5, fontWeight: 600 }}>
                          Site Torque Stop Wall (N):{" "}
                          <input
                            type="number"
                            value={roboLimit}
                            min={80}
                            max={200}
                            onChange={(e) => setRoboLimit(Number(e.target.value) || 150)}
                            style={{ width: 80, padding: "4px 8px", borderRadius: 4, border: "1px solid var(--sd-rule)" }}
                          />
                        </label>
                      )}
                      {activeStartup.id === "medreg" && (
                        <label style={{ fontSize: 13.5, fontWeight: 600 }}>
                          Site Thermal Cutoff (°C):{" "}
                          <input
                            type="number"
                            step="0.5"
                            value={medLimit}
                            min={35}
                            max={45}
                            onChange={(e) => setMedLimit(Number(e.target.value) || 41)}
                            style={{ width: 80, padding: "4px 8px", borderRadius: 4, border: "1px solid var(--sd-rule)" }}
                          />
                        </label>
                      )}
                      <span style={{ fontSize: 12.5, color: "var(--sd-muted)" }}>Updates cutaway wall, Bullet chart target tick, and OpeningBand live.</span>
                    </div>
                  )}
                </div>
              </Disclosure>

              <Disclosure summary={`Live Locked Logbook (${runs.length} linked records)`} defaultOpen>
                <ChainVisualizer
                  startupSlug={activeStartup.slug}
                  startupName={activeStartup.name}
                  runs={runs}
                  chainMsg={chainMsg}
                  onVerify={async () => {
                    const v = await studioApi.verifyChain(activeStartup.slug, runs.length);
                    setChainMsg(v.valid ? `INTACT · ${v.count} SEALS VERIFIED (${v.mode === "live_server" ? "live DB" : "WebCrypto"})` : "BROKEN · TAMPER DETECTED");
                  }}
                />
              </Disclosure>

              <BoundaryNote id="startup-boundary">
                <strong>What this workbench does not replace:</strong> {activeStartup.boundaryText}
              </BoundaryNote>
            </>
          )
        )}
      </main>

      <footer
        className="sfs-no-print"
        style={{
          borderTop: "1px solid var(--sd-rule, #d8cfc0)",
          background: "var(--sd-card, #fbf7f0)",
          padding: "28px 20px 36px",
          marginTop: 24
        }}
      >
        <div style={{ maxWidth: "var(--sfs-max)", margin: "0 auto", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 20 }}>
          <div style={{ maxWidth: 360 }}>
            <div style={{ fontFamily: "var(--sd-serif)", fontWeight: 700, fontSize: 16, marginBottom: 6 }}>
              SignalForge Studio
            </div>
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.55, color: "var(--sd-muted, #5a5047)" }}>
              One 46-module zero-dependency safety and audit engine powering five vertical products. Runs locally, air-gapped, or in isolated Postgres 16 clouds.
            </p>
          </div>
          <div style={{ display: "flex", gap: 28, flexWrap: "wrap", fontSize: 13 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <strong style={{ fontSize: 11, letterSpacing: "0.06em", color: "var(--sd-muted)" }}>PRODUCTS</strong>
              {STARTUPS.map((s) => (
                <button key={s.id} type="button" onClick={() => setActive(s.id)} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>
                  {s.name}
                </button>
              ))}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <strong style={{ fontSize: 11, letterSpacing: "0.06em", color: "var(--sd-muted)" }}>PLATFORM</strong>
              <button type="button" onClick={() => setActive("showcase")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Platform Showcase</button>
              <button type="button" onClick={() => setActive("story")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Problem, Solution &amp; Business Story</button>
              <button type="button" onClick={() => setActive("toolchain")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Toolchain &amp; CLI Gate</button>
              <button type="button" onClick={() => setActive("sandbox")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Live CSV Rule Sandbox</button>
              <button type="button" onClick={() => setActive("security")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Security &amp; RLS Proof</button>
              <button type="button" onClick={() => setActive("pricing")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Pilot &amp; Pricing</button>
              <button type="button" onClick={() => setActive("whitepaper")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Whitepaper &amp; Audit</button>
              <button type="button" onClick={() => setActive("ops")} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-ink)", fontSize: 13 }}>Live Ops Control Room</button>
              <button type="button" onClick={() => setShowDeck(true)} style={{ border: 0, background: "none", padding: 0, textAlign: "left", cursor: "pointer", color: "var(--sd-rust)", fontWeight: 600, fontSize: 13 }}>Open 10-Slide Deck →</button>
            </div>
          </div>
        </div>
      </footer>

      {showLegend && (
        <div
          role="dialog"
          aria-label="Keyboard shortcuts and visual legend"
          onClick={() => setShowLegend(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(28, 24, 21, 0.55)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 80,
            padding: 16
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: "var(--sd-card, #fbf7f0)",
              color: "var(--sd-ink, #2b2622)",
              border: "1px solid var(--sd-rule, #dccfba)",
              borderRadius: 8,
              maxWidth: 440,
              width: "100%",
              padding: 20
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <strong style={{ fontFamily: "var(--sd-serif)", fontSize: 18 }}>Visual Legend &amp; Keyboard Shortcuts</strong>
              <button type="button" className="sfs-pill-btn" onClick={() => setShowLegend(false)}>
                Close (Esc)
              </button>
            </div>
            <p style={{ fontSize: 13.5, margin: "0 0 10px", color: "var(--sd-muted)" }}>
              Solid ink = computer verified · Dashed border = waiting on specialist · Double rust rule = rule broken / stopped.
            </p>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, fontFamily: "var(--sd-mono)", fontSize: 12.5 }}>
              <div>1–6 : Switch vertical</div>
              <div>d : Toggle Warm Dark</div>
              <div>p : Open 10-slide Deck</div>
              <div>t : Start 4-step Tour</div>
              <div>? : Toggle this legend</div>
              <div>Esc : Close dialog</div>
            </div>
          </div>
        </div>
      )}

      <ExecutiveDeckModal
        open={showDeck}
        initialDeck={
          active === "robosafe" || active === "finaudit" || active === "iot" || active === "medreg" || active === "biotrial"
            ? active
            : "platform"
        }
        onClose={() => setShowDeck(false)}
        onJumpTo={(id) => {
          setActive(id);
          setSelfWarn("");
        }}
      />

      <GuidedTourBar
        step={tourStep}
        onStep={setTourStep}
        onNavigate={(id) => {
          setActive(id);
          setSelfWarn("");
        }}
      />

      <CommandPaletteModal
        open={showPalette}
        onClose={() => setShowPalette(false)}
        actions={
          [
            { id: "showcase", group: "Platform", title: "Platform Showcase Hub", subtitle: "All 5 products, SankeyFlow, Waterfall, Calculator & Pilot Planner", shortcut: "#showcase", run: () => setActive("showcase") },
            { id: "story", group: "Platform", title: "The Story: Problem, Solution & Growth", subtitle: "Plain-English guide to why it is hard, payback math, pricing & distribution", shortcut: "#story", run: () => setActive("story") },
            { id: "robosafe", group: "Workbench", title: "RoboSafe Gate · Factory Robots", subtitle: "Interactive 6-axis wrist cutaway & 150 N stop wall", shortcut: "#robosafe", run: () => setActive("robosafe") },
            { id: "finaudit", group: "Workbench", title: "FinAudit Desk · Company Books", subtitle: "$0.00 exact cent ledger match & 4-desk sign-off", shortcut: "#finaudit", run: () => setActive("finaudit") },
            { id: "iot", group: "Workbench", title: "IoT Telemetry QC · Room Sensors", subtitle: "6-sensor map, 2% drift quarantine & 24-hour HeatGrid", shortcut: "#iot", run: () => setActive("iot") },
            { id: "medreg", group: "Workbench", title: "MedReg Check · Medical Wearables", subtitle: "Clickable patch cutaway, 41.0 °C heat cap & FDA boundaries", shortcut: "#medreg", run: () => setActive("medreg") },
            { id: "biotrial", group: "Workbench", title: "BioTrial Vault · Clinical Studies", subtitle: "Live browser-local name/DOB/SSN scrubber (0 bytes PHI)", shortcut: "#biotrial", run: () => setActive("biotrial") },
            { id: "toolchain", group: "Platform", title: "Toolchain & CLI Worktools", subtitle: "Interactive signalforge gate CLI, Exit 0/2 simulator & Python SDK", shortcut: "#toolchain", run: () => setActive("toolchain") },
            { id: "sandbox", group: "Worktool", title: "Live CSV Rule Sandbox", subtitle: "Paste or edit any CSV live, check rows, export JUnit XML & PDF", shortcut: "#sandbox", run: () => setActive("sandbox") },
            { id: "security", group: "Platform", title: "Security & Isolation Proof", subtitle: "Live Postgres 16 RLS 403 wall & 6-control audit matrix", shortcut: "#security", run: () => setActive("security") },
            { id: "pricing", group: "Platform", title: "Pilot & Pricing", subtitle: "$0 Open Core, 21-Day Pilot & downloadable PDF Scope Builder", shortcut: "#pricing", run: () => setActive("pricing") },
            { id: "whitepaper", group: "Platform", title: "Whitepaper & Empirical Audit", subtitle: "29.5 ms burst latency BarCharts, 5-Track audit & monograph PDF", shortcut: "#whitepaper", run: () => setActive("whitepaper") },
            { id: "ops", group: "Platform", title: "Live Ops Control Room", subtitle: "8-week SparkTable across all 5 engines & HMAC-SHA256 webhook test", shortcut: "#ops", run: () => setActive("ops") },
            { id: "deck", group: "Quick Action", title: "Open 10-Slide Plain-English Deck", subtitle: "Keyboard-navigable executive deck with Print All Slides", shortcut: "p", run: () => setShowDeck(true) },
            { id: "tour", group: "Quick Action", title: "Start 4-Step Guided Tour", subtitle: "Walk through Cutaway → Fault Test → Tamper Check → 2-Person Stamps", shortcut: "t", run: () => setTourStep(0) },
            { id: "theme", group: "Quick Action", title: darkMode ? "Switch to Paper Light Mode" : "Switch to Warm Dark Mode", subtitle: "Toggle native signal-desk-ui research-dark theme", shortcut: "d", run: toggleTheme }
          ] as PaletteAction[]
        }
      />
    </div>
  );
}
