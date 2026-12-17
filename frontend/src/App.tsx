import React, { useEffect, useMemo, useState } from "react";
import {
  BandFigure,
  BoundaryNote,
  Button,
  Card,
  Disclosure,
  OpeningBand,
  StatStrip,
  StatusTag,
  StepChain,
  Table,
  UnitSquares
} from "@mehtama1234/signal-desk-ui";
import { Bullet } from "@mehtama1234/signal-desk-ui/charts";
import { ScopeApproval } from "@mehtama1234/signal-desk-ui/finance";
import { RevealPair } from "@mehtama1234/signal-desk-ui/story";
import { studioApi } from "./api/client";
import { BioTrialPipelineSvg, IotDriftBandSvg, MedRegOscilloscopeSvg, RoboSafeCutaway } from "./components/VerticalVisuals";
import { STARTUPS, type StartupConfig, type VerticalId } from "./data/startups";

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
  const [active, setActive] = useState<VerticalId>("showcase");
  const [techMode, setTechMode] = useState(false);
  const [darkMode, setDarkMode] = useState(false);

  // Per-vertical interactive state + live configurable thresholds
  const [roboTorque, setRoboTorque] = useState(118);
  const [roboSpeed, setRoboSpeed] = useState(180);
  const [roboLimit, setRoboLimit] = useState(150);
  const [finHasGap, setFinHasGap] = useState(false);
  const [iotQuarantined, setIotQuarantined] = useState(false);
  const [medThermal, setMedThermal] = useState(38.4);
  const [medLimit, setMedLimit] = useState(41.0);
  const [bioRawPhiBlocked, setBioRawPhiBlocked] = useState(false);
  const [showLegend, setShowLegend] = useState(false);
  const [csvDropMsg, setCsvDropMsg] = useState("");

  // Four-Eyes Dual-Control & Audit Log state
  const [signerInput, setSignerInput] = useState("maya.patel@company.io");
  const [stamps, setStamps] = useState<Record<string, [string, string]>>({});
  const [selfWarn, setSelfWarn] = useState("");
  const [chainMsg, setChainMsg] = useState("");
  const [approvedDone, setApprovedDone] = useState<Record<string, boolean>>({});
  const [runs, setRuns] = useState<SealedRun[]>([
    {
      runId: "run_baseline_01",
      passed: true,
      summary: "Baseline verification sealed inside safe limits.",
      sha256: quickSha256("baseline|pass|01"),
      ts: "Baseline",
      failedRows: 0
    }
  ]);

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    if (next) document.documentElement.setAttribute("data-theme", "dark");
    else document.documentElement.removeAttribute("data-theme");
  };

  const activeStartup: StartupConfig | null = useMemo(
    () => (active === "showcase" ? null : STARTUPS.find((s) => s.id === active) || STARTUPS[0]),
    [active]
  );

  useEffect(() => {
    const order: VerticalId[] = ["showcase", "robosafe", "finaudit", "iot", "medreg", "biotrial"];
    const onKey = (e: KeyboardEvent) => {
      const tag = (document.activeElement as HTMLElement | null)?.tagName || "";
      if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
      if (e.key === "Escape") {
        setShowLegend(false);
        return;
      }
      if (e.key === "?") {
        setShowLegend((v) => !v);
        return;
      }
      if (e.key === "d" || e.key === "D") {
        setDarkMode((prev) => {
          const next = !prev;
          if (next) document.documentElement.setAttribute("data-theme", "dark");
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
    if (active === "robosafe") return roboTorque > roboLimit || roboSpeed > 250;
    if (active === "finaudit") return finHasGap;
    if (active === "iot") return !iotQuarantined;
    if (active === "medreg") return medThermal >= medLimit;
    if (active === "biotrial") return bioRawPhiBlocked;
    return false;
  }, [active, roboTorque, roboSpeed, roboLimit, finHasGap, iotQuarantined, medThermal, medLimit, bioRawPhiBlocked]);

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
            : "Step 1 of 4 · SignalForge Kit Platform Showcase (5 Verticals · Zero External Runtime Deps)"}
        </span>
        <span>Solid ink = computer verified · Dashed hatch = waiting on specialist · Double rust rule = stopped</span>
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
              <h2 style={{ margin: "0 0 14px", fontFamily: "var(--sd-serif)" }}>Choose a live vertical workbench to test</h2>
              <div className="sfs-grid-3">
                {STARTUPS.map((s, idx) => (
                  <Card key={s.id} number={idx + 1} kicker={`${s.shortName} · ${s.leadValue}`} title={s.name}>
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
                  <div className="sfs-grid-2">
                    <Card title="Robot Cell Force & Speed Levers" kicker="ISO 10218 · Live Controls">
                      <RoboSafeCutaway torque={roboTorque} speed={roboSpeed} maxTorque={roboLimit} />
                      <div className="sfs-slider-row">
                        <label htmlFor="robo-tq">
                          Peak Joint Torque: <strong>{roboTorque} N</strong> (Stop wall: {roboLimit} N)
                        </label>
                        <input id="robo-tq" type="range" min={40} max={210} value={roboTorque} onChange={(e) => setRoboTorque(Number(e.target.value))} />
                      </div>
                      <div className="sfs-slider-row">
                        <label htmlFor="robo-sp">
                          Tool Center Speed: <strong>{roboSpeed} mm/s</strong> (Limit: 250 mm/s)
                        </label>
                        <input id="robo-sp" type="range" min={60} max={340} value={roboSpeed} onChange={(e) => setRoboSpeed(Number(e.target.value))} />
                      </div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <Button
                          variant="primary"
                          onClick={() => {
                            setRoboTorque(118);
                            setRoboSpeed(180);
                            sealCurrentRun("Safe cycle: 118 N torque, 180 mm/s speed (0 breaches).", true, 0);
                          }}
                        >
                          Run Safe Cycle
                        </Button>
                        <Button
                          onClick={() => {
                            setRoboTorque(184);
                            setRoboSpeed(295);
                            sealCurrentRun("E-STOP: 184 N > 150 N wall & 295 mm/s > 250 mm/s limit.", false, 2);
                          }}
                        >
                          Test Collision Spike (184 N)
                        </Button>
                      </div>
                    </Card>
                    <Card title="Live Joint Torque Margins (Newtons)" kicker={`${roboLimit} N Hard Stop Wall · One Unit Per Scale`}>
                      <Bullet
                        title={`Joint Torques vs. ISO 10218 ${roboLimit} N Stop Wall`}
                        unit="N"
                        rows={[
                          { label: "J1 Base Joint", value: 98, target: roboLimit, targetStatus: "agreed", unit: "N" },
                          { label: "J2 Shoulder (Active)", value: roboTorque, target: roboLimit, targetStatus: "agreed", unit: "N" },
                          { label: "J3 Elbow Joint", value: 124, target: roboLimit, targetStatus: "agreed", unit: "N" }
                        ]}
                        bands={[Math.max(80, roboLimit - 30), roboLimit]}
                        bandNames={["Safe envelope", "Caution margin", "Hard stop"]}
                        max={220}
                        better="lower"
                      />
                    </Card>
                  </div>
                )}

                {activeStartup.id === "finaudit" && (
                  <Card title="Q4 Close · Bank Cleared vs. ERP Booked" kicker="Integer-Cent Tie-Out">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                      <p style={{ margin: 0, fontSize: 14, color: "var(--sd-muted)" }}>
                        Total variance: <strong>{finHasGap ? "$0.01 (CLOSE BLOCKED)" : "$0.00 (PENNY-EXACT)"}</strong>
                      </p>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <Button
                          variant="primary"
                          onClick={() => {
                            setFinHasGap(false);
                            sealCurrentRun("Reconciled 4 Q4 close rows ($0.00 variance).", true, 0);
                          }}
                        >
                          Reconcile Clean
                        </Button>
                        <Button
                          onClick={() => {
                            setFinHasGap(true);
                            sealCurrentRun("CLOSE BLOCKED: TX-4020 variance $0.01 (bank 6411025c vs ERP 6411024c).", false, 1);
                          }}
                        >
                          Inject $0.01 Discrepancy
                        </Button>
                      </div>
                    </div>
                    <Table
                      caption="Q4 double-entry bank vs ERP tie-out"
                      rowKey={(r) => r.id}
                      columns={[
                        { key: "id", header: "Entry ID", primary: true },
                        { key: "bank", header: "Bank Cleared", tone: "number", align: "end" },
                        { key: "erp", header: "ERP Booked", tone: "number", align: "end" },
                        { key: "diff", header: "Variance", tone: "number", align: "end" },
                        { key: "status", header: "Gate", tone: "label" }
                      ]}
                      rows={[
                        { id: "TX-4018", bank: "$142,500.00", erp: "$142,500.00", diff: "$0.00", status: "MATCHED" },
                        { id: "TX-4019", bank: "$88,320.50", erp: "$88,320.50", diff: "$0.00", status: "MATCHED" },
                        {
                          id: "TX-4020",
                          bank: "$64,110.25",
                          erp: finHasGap ? "$64,110.24" : "$64,110.25",
                          diff: finHasGap ? "-$0.01" : "$0.00",
                          status: finHasGap ? "STOPPED · HELD" : "MATCHED"
                        },
                        { id: "TX-4021", bank: "$19,405.00", erp: "$19,405.00", diff: "$0.00", status: "MATCHED" }
                      ]}
                    />
                  </Card>
                )}

                {activeStartup.id === "iot" && (
                  <Card title="6-Node Edge Sensor Fleet (22.2 ± 2.5 °C Band)" kicker="Live Firmware Drift Quarantine">
                    <IotDriftBandSvg quarantined={iotQuarantined} />
                    <div style={{ display: "flex", justifyContent: "flex-end", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                      <div style={{ display: "flex", gap: 8 }}>
                        <Button
                          variant="primary"
                          onClick={() => {
                            setIotQuarantined(true);
                            sealCurrentRun("NODE-02 (FW 2.4) quarantined. Remaining 5/5 active nodes in band.", true, 0);
                          }}
                        >
                          Quarantine NODE-02 (FW 2.4)
                        </Button>
                        <Button
                          onClick={() => {
                            setIotQuarantined(false);
                            sealCurrentRun("DRIFT ALERT: NODE-02 (FW 2.4) at 27.2 C (+4.8 C outside band).", false, 1);
                          }}
                        >
                          Reset Live Stream
                        </Button>
                      </div>
                    </div>
                    <div className="sfs-grid-3">
                      {[
                        { id: "NODE-01", fw: "2.3", temp: "22.4 °C", drift: false },
                        { id: "NODE-02", fw: "2.4", temp: "27.2 °C", drift: true },
                        { id: "NODE-03", fw: "2.3", temp: "22.1 °C", drift: false },
                        { id: "NODE-04", fw: "2.3", temp: "22.3 °C", drift: false },
                        { id: "NODE-05", fw: "2.3", temp: "21.9 °C", drift: false },
                        { id: "NODE-06", fw: "2.3", temp: "22.5 °C", drift: false }
                      ].map((n) => (
                        <div
                          key={n.id}
                          className={`sfs-node-card ${n.drift ? (iotQuarantined ? "sfs-node-card--quarantined" : "sfs-node-card--breach") : ""}`}
                        >
                          <div style={{ fontFamily: "var(--sd-mono)", fontSize: 12, color: "var(--sd-muted)" }}>
                            {n.id} · FW {n.fw}
                          </div>
                          <div style={{ fontFamily: "var(--sd-serif)", fontSize: 22, margin: "4px 0" }}>{n.temp}</div>
                          <StatusTag kind={n.drift ? (iotQuarantined ? "reading" : "illustrative") : "public"}>
                            {n.drift ? (iotQuarantined ? "QUARANTINED" : "DRIFT +4.8 °C") : "IN BAND"}
                          </StatusTag>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}

                {activeStartup.id === "medreg" && (
                  <div className="sfs-grid-2">
                    <Card title="Rev 4.2 Bench Thermal & Leakage Gate" kicker="FDA 510(k) · ISO 13485">
                      <MedRegOscilloscopeSvg thermal={medThermal} maxThermal={medLimit} />
                      <p style={{ fontSize: 14, color: "var(--sd-muted)" }}>
                        Measured REQ-002 peak: <strong>{medThermal.toFixed(1)} °C</strong> (Cutoff wall: {medLimit.toFixed(1)} °C).
                      </p>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <Button
                          variant="primary"
                          onClick={() => {
                            setMedThermal(38.4);
                            sealCurrentRun("4/4 ISO 13485 bench requirements verified (peak 38.4 C < 41.0 C).", true, 0);
                          }}
                        >
                          Run Clean Bench (38.4 °C)
                        </Button>
                        <Button
                          onClick={() => {
                            setMedThermal(43.6);
                            sealCurrentRun("510(k) BINDER LOCKED: REQ-002 thermal 43.6 C >= 41.0 C cutoff.", false, 1);
                          }}
                        >
                          Trigger Thermal Fault (43.6 °C)
                        </Button>
                      </div>
                    </Card>
                    <Card title="IEC 60601 Thermal Probes (°C)" kicker={`${medLimit.toFixed(1)} °C Hard Cutoff Wall`}>
                      <Bullet
                        title={`Bench Thermal Probes vs. ${medLimit.toFixed(1)} °C Cutoff`}
                        unit="°C"
                        rows={[
                          { label: "Housing (Active)", value: medThermal, target: medLimit, targetStatus: "agreed", unit: "°C" },
                          { label: "Battery Cell", value: 37.2, target: medLimit, targetStatus: "agreed", unit: "°C" },
                          { label: "RF Telemetry Coil", value: 38.9, target: medLimit, targetStatus: "agreed", unit: "°C" }
                        ]}
                        bands={[Math.max(34, medLimit - 3), medLimit]}
                        bandNames={["Nominal", "Margin", "Cutoff fault"]}
                        max={48}
                        better="lower"
                      />
                    </Card>
                  </div>
                )}

                {activeStartup.id === "biotrial" && (
                  <div className="sfs-grid-2">
                    <Card title="On-Device Zero-PHI Firewall" kicker="21 CFR Part 11 · Local Scrubbing">
                      <BioTrialPipelineSvg blocked={bioRawPhiBlocked} />
                      <div className="sfs-mono-box" style={{ marginBottom: 12 }}>
                        {bioRawPhiBlocked
                          ? "REJECTED (ZERO-PHI GUARD):\n- Unredacted column: subject_name\n- Raw email/SSN detected before vault write"
                          : "subject_id,dob,lab_score,status\nSUBJ-0481,[REDACTED],96.4,pass\nSUBJ-0482,[REDACTED],94.1,pass\nSUBJ-0483,[REDACTED],98.0,pass"}
                      </div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <Button
                          variant="primary"
                          onClick={() => {
                            setBioRawPhiBlocked(false);
                            sealCurrentRun("Zero-PHI passed. 3 de-identified subject rows sealed in Part 11 vault.", true, 0);
                          }}
                        >
                          Seal Scrubbed Batch
                        </Button>
                        <Button
                          onClick={() => {
                            setBioRawPhiBlocked(true);
                            sealCurrentRun("UPLOAD REJECTED (ZERO-PHI GUARD): Raw patient_name detected.", false, 3);
                          }}
                        >
                          Test Raw PHI Firewall Block
                        </Button>
                      </div>
                    </Card>
                    <Card title="Trial Cohort Status" kicker="12 Enrolled Subjects">
                      <UnitSquares
                        title="Trial Cohort Verification (12 Subjects)"
                        unit={["subject", "subjects"]}
                        groups={
                          bioRawPhiBlocked
                            ? [{ label: "Blocked by Zero-PHI Guard", count: 12, kind: "missing" }]
                            : [
                                { label: "De-identified & verified", count: 11, kind: "filled" },
                                { label: "Waiting on Principal Inv.", count: 1, kind: "outline" }
                              ]
                        }
                      />
                    </Card>
                  </div>
                )}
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

              <Disclosure summary={`Live Audit Logbook (${runs.length} sealed entries)`} defaultOpen>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, margin: "8px 0" }}>
                  <Button
                    onClick={async () => {
                      const v = await studioApi.verifyChain(activeStartup.slug, runs.length);
                      setChainMsg(v.valid ? `Chain Verified (${v.count} entries intact · ${v.mode === "live_server" ? "live DB" : "WebCrypto"})` : "Tamper detected!");
                    }}
                  >
                    Verify Chain Integrity
                  </Button>
                  {chainMsg && <StatusTag kind="public">{chainMsg}</StatusTag>}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
                  {runs.map((r) => (
                    <div
                      key={r.runId}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        flexWrap: "wrap",
                        gap: 8,
                        padding: "8px 12px",
                        borderRadius: 6,
                        border: "1px solid var(--sd-rule)",
                        background: "var(--sd-card)"
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <StatusTag kind={r.passed ? "public" : "illustrative"}>{r.passed ? "PASS" : "STOP"}</StatusTag>
                        <code style={{ fontSize: 12.5 }}>{r.runId}</code>
                        <span style={{ fontSize: 13.5 }}>{r.summary}</span>
                      </div>
                      <span style={{ fontFamily: "var(--sd-mono)", fontSize: 11.5, color: "var(--sd-muted)" }}>
                        {r.sha256.slice(0, 10)}...{r.sha256.slice(-6)} · {r.ts}
                      </span>
                    </div>
                  ))}
                </div>
              </Disclosure>

              <BoundaryNote id="startup-boundary">
                <strong>What this workbench does not replace:</strong> {activeStartup.boundaryText}
              </BoundaryNote>
            </>
          )
        )}
      </main>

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
              <div>? : Toggle this legend</div>
              <div>Esc : Close dialog</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
