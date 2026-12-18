import React, { useState } from "react";
import {
  BoundaryNote,
  Button,
  Card,
  OpeningBand,
  StatStrip,
  StatusTag,
  StepChain
} from "@mehtama1234/signal-desk-ui";
import { BarChart } from "@mehtama1234/signal-desk-ui/charts";

interface Props {
  onNavigate: (page: "showcase" | "robosafe" | "finaudit" | "iot" | "medreg" | "biotrial" | "sandbox" | "pricing") => void;
  onDownloadBriefPdf: (filename: string, title: string, verdict: string, lines: string[]) => void;
}

type StartupPlaybookId = "robosafe" | "finaudit" | "iot" | "medreg" | "biotrial";

interface StartupPlaybook {
  id: StartupPlaybookId;
  name: string;
  tagline: string;
  buyer: string;
  problem: string;
  whyHard: string;
  uniqueValue: string;
  whyCare: string;
  monetization: string;
  channels: string[];
  failureCost: string;
  pilotPrice: string;
}

const STARTUP_PLAYBOOKS: StartupPlaybook[] = [
  {
    id: "robosafe",
    name: "RoboSafe Gate",
    tagline: "Factory Robots · Force, Speed & E-Stop Gate",
    buyer: "VP of Manufacturing, Robotics Safety Lead, Cell Integrator",
    problem: "Factory teams update robot software every few weeks and still check giant 1000 Hz joint-torque spreadsheets by eye, approving updates in chat threads.",
    whyHard: "A brief 40 ms wrist spike past 150 N or a slow emergency-stop relay hides inside 40,000 rows, and factory floors are often air-gapped with zero cloud access.",
    uniqueValue: "Runs completely offline in 0.03 s, blocks CI promotion with Exit 2 on any joint breach, plots live old-vs-new waveforms, and requires two named floor stamps.",
    whyCare: "One robot injury or line recall costs $195k+ and weeks of downtime; RoboSafe cuts firmware safety prep from 72 hours to 4 hours.",
    monetization: "$0 local CLI for bench testing → $1,800/mo per factory cell line → $4,500/mo multi-plant license.",
    channels: ["Open-source CI gate for ROS2/UR/FANUC engineers", "Robotics system integrators bundling RoboSafe into cell handoffs", "Factory safety consultants who audit cobot cells"],
    failureCost: "$195,000+ recall / line halt",
    pilotPrice: "$1,800 / mo"
  },
  {
    id: "finaudit",
    name: "FinAudit Desk",
    tagline: "Company Books · Exact Penny Bank-vs-Ledger Close",
    buyer: "Controller, VP of Finance, Fractional CFO, Audit Partner",
    problem: "Accounting teams spend up to 240 hours per quarter chasing tiny rounding gaps, duplicate wires, and scattered email approvals across spreadsheets.",
    whyHard: "Even a -$0.01 mismatch or duplicate wire ID invalidates a clean close, and external CPAs reject tools that cannot prove which exact file was reconciled.",
    uniqueValue: "Exact integer-cent reconciliation (zero AI guessing), 4-desk sign-off ladder, server-side 403 block on self-approval, and a SHA-256 locked CPA workpaper packet.",
    whyCare: "One delayed close or audit finding costs $140k+ in extra CPA fees and board delays; FinAudit cuts close prep by 93% (240 hrs → 18 hrs).",
    monetization: "$0 local tie-out CLI → $1,800/mo single entity → $4,500/mo multi-subsidiary group (US/EU/HoldCo).",
    channels: ["Regional CPA firms & fractional CFO networks", "Auditor PDF viral loop (external auditors ask other clients for the same packet)", "NetSuite / SAP close consultants"],
    failureCost: "$140,000+ audit delay / fees",
    pilotPrice: "$1,800 / mo"
  },
  {
    id: "iot",
    name: "IoT Telemetry QC",
    tagline: "Cold Rooms & Facilities · Live Sensor Drift Quarantine",
    buyer: "Cold-Chain Quality Manager, Facility Ops Lead, Cleanroom Director",
    problem: "One drifting temperature sensor quietly spoils an entire day of cold-room or warehouse compliance reports before anyone notices.",
    whyHard: "Backfilling missing or paused readings with fake zeros fails compliance audits, and taking an entire cold room offline for one bad sensor halts operations.",
    uniqueValue: "Quarantines the exact drifting sensor in 20 ms while keeping healthy sensors live, renders paused hours with honest hatching, and runs on an offline edge box.",
    whyCare: "One spoiled vaccine or food batch costs $65k+; IoT QC cuts sensor drift investigation from 8 hours to 12 minutes.",
    monetization: "$0 edge check CLI → $1,800/mo per building/vault → $4,500/mo multi-facility fleet.",
    channels: ["Cold-chain validation & GMP mapping consultants", "Building management system (BMS) & sensor hardware resellers", "Food & pharma QA compliance communities"],
    failureCost: "$65,000+ spoiled cold batch",
    pilotPrice: "$1,800 / mo"
  },
  {
    id: "medreg",
    name: "MedReg Check",
    tagline: "Medical Wearables · Skin Heat, Leakage & Lab Trace Gate",
    buyer: "VP of Quality & Regulatory (QA/RA), Medical Hardware Lead",
    problem: "Wearable device teams spend 160+ hours manually cross-checking thermal, stray-current, and radio-drop lab CSVs into FDA 510(k) verification folders.",
    whyHard: "Crossing 41.0 °C or 10 µA risks patient burns or shock, and software tools often fail QMS audits when they rely on 100+ unaudited third-party packages.",
    uniqueValue: "Zero external PyPI packages (easy QMS validation), clickable device cutaway, pure-unit °C Bullet charts, and honest scope rings separating lab math from FDA review.",
    whyCare: "One failed lab submission or 510(k) hold delays launch by 3–6 months ($200k+ burn); MedReg cuts folder assembly from 160 hrs to 15 hrs.",
    monetization: "$0 lab bench CLI → $1,800/mo per hardware program → $4,500/mo multi-device QMS suite.",
    channels: ["Accredited EMC & thermal medical testing labs", "Independent FDA 510(k) & ISO 13485 regulatory consultants", "Medical hardware incubators & design houses"],
    failureCost: "$200,000+ filing delay",
    pilotPrice: "$1,800 / mo"
  },
  {
    id: "biotrial",
    name: "BioTrial Vault",
    tagline: "Clinical Studies · Zero-PHI Browser Scrubber & Study Vault",
    buyer: "Clinical Operations Lead, Principal Investigator, CRO Data Manager",
    problem: "Clinical coordinators manually delete patient names, birthdays, emails, and SSNs in Excel before emailing study CSVs to sponsors.",
    whyHard: "Uploading raw files to a cloud scrubber already leaks private patient data in transit; one missed column creates an immediate HIPAA/GDPR privacy incident.",
    uniqueValue: "Scrubs private fields locally inside the browser (0 raw bytes ever leave the clinic), enforces a second server privacy wall, and isolates every site via Postgres 16 RLS.",
    whyCare: "One clinical privacy breach or site freeze costs $280k+; BioTrial cuts study export prep from 56 hours to 4 hours.",
    monetization: "$0 local scrubber CLI → $1,800/mo per trial site → $4,500/mo multi-site sponsor / CRO license.",
    channels: ["Contract Research Organizations (CROs) running multi-site trials", "Academic hospital clinical research offices", "IRB & clinical data privacy auditors"],
    failureCost: "$280,000+ privacy incident",
    pilotPrice: "$1,800 / mo"
  }
];

const HARD_REASONS = [
  {
    num: 1,
    kicker: "TINY NUMBERS, HUGE STAKES",
    title: "One penny or one degree breaks the whole release",
    text: "In normal software, a 0.1% bug is annoying. In robotics, accounting, cold rooms, medical patches, and clinical trials, a single -$0.01 gap or a 1-second force spike stops a factory line or fails an audit."
  },
  {
    num: 2,
    kicker: "CLOUD TOOLS GET BLOCKED",
    title: "Factories and hospitals cannot upload raw data to random clouds",
    text: "Clinic coordinators cannot upload patient names to a web tool, and factory floors often sit behind strict firewalls. Software has to run cleanly offline with zero fragile third-party packages."
  },
  {
    num: 3,
    kicker: "NO GUESSING ALLOWED",
    title: "Auditors reject 'smart guesses' — they demand repeatable math",
    text: "You cannot ask an AI chatbot if a robot is safe or if the books balance. Every check must run the exact same deterministic rule every time and show the exact line number that failed."
  },
  {
    num: 4,
    kicker: "PROOF OVER PROMISES",
    title: "Spreadsheets and chat threads cannot prove nobody edited history",
    text: "Six months later, an auditor asks: 'Which exact file did you check, and which two qualified people approved it?' Without a hash-chained logbook and hard self-approval blocks, teams scramble for weeks."
  }
];

export function ProblemSolutionStoryPage({ onNavigate, onDownloadBriefPdf }: Props) {
  const [selectedStartupId, setSelectedStartupId] = useState<StartupPlaybookId>("robosafe");
  const activePlaybook = STARTUP_PLAYBOOKS.find((p) => p.id === selectedStartupId) || STARTUP_PLAYBOOKS[0];

  const downloadStartupBrief = (p: StartupPlaybook) => {
    onDownloadBriefPdf(
      `${p.id}_business_playbook.pdf`,
      `${p.name} — Plain-English Problem, Solution & Go-To-Market Brief`,
      "STARTUP_BUSINESS_PLAYBOOK",
      [
        `Startup: ${p.name} (${p.tagline})`,
        `Target Buyer: ${p.buyer}`,
        `Problem: ${p.problem}`,
        `Why It Is Hard: ${p.whyHard}`,
        `Unique Value: ${p.uniqueValue}`,
        `Why Buyers Care: ${p.whyCare}`,
        `How It Makes Money: ${p.monetization}`,
        `Distribution Channels: ${p.channels.join(" | ")}`
      ]
    );
  };

  const downloadBrief = () => {
    onDownloadBriefPdf(
      "signalforge_problem_solution_business_brief.pdf",
      "SignalForge Kit — Plain-English Problem, Solution & Business Brief",
      "INVESTOR_AND_BUYER_BRIEF",
      [
        "1. Problem: High-stakes teams still check safety & audit files in spreadsheets (72-240 hrs/batch).",
        "2. Why It Is Hard: Exact math required, air-gap constraints, zero tolerance for edited history.",
        "3. Unique Value: 1 zero-dependency core (46 modules) powers 5 regulated products.",
        "4. Why Care: Prevents $50k-$500k recalls/delays while cutting prep time by 91%-97%.",
        "5. Business Model: $0 Open Core CLI -> $1,800/mo 21-Day Pilot -> $4,500/mo Full Platform.",
        "6. Distribution: Zero-dep CLI adoption, Auditor PDF viral loop, Live Sandbox demos, Hardware/ERP partners."
      ]
    );
  };

  return (
    <>
      <OpeningBand
        kicker="THE PLAIN-ENGLISH STORY · PROBLEM · SOLUTION · BUSINESS MODEL · GROWTH"
        title={
          <>
            Why spreadsheets fail high-stakes teams — <em>and how one simple engine fixes it</em>
          </>
        }
        dek="No buzzwords, no jargon. Here is the exact problem we solve, why nobody has solved it cleanly across industries yet, why buyers care, how we make money, and how customers find us."
        readFirstHref="#story-boundary"
        value="91–97%"
        condition="Manual checking and paperwork time removed per batch — while giving auditors mathematical proof they can verify offline."
        tag={<StatusTag kind="public">PLAIN-ENGLISH BRIEF</StatusTag>}
        scale={{ value: 94, max: 100 }}
        scaleNote="One shared 46-module engine underneath · Five high-stakes products on top."
        doesNotEstablish={[
          "Not a promise of automatic regulatory approval or revenue — market figures below are illustrative planning ranges."
        ]}
      />

      <StatStrip
        items={[
          { label: "Manual work per batch today", value: "72–240 hrs" },
          { label: "Check time with SignalForge", value: "0.03 sec" },
          { label: "Entry pilot price", value: "$1,800 / mo" },
          { label: "Full platform license", value: "$4,500 / mo" }
        ]}
      />

      {/* CHAPTER 1: VISUAL PROBLEM VS SOLUTION DIAGRAM */}
      <Card title="1. The Problem Space vs. Our Solution Space" kicker="What teams actually do today (left) vs. how SignalForge works (right)">
        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 840 246"
            width="100%"
            style={{
              minWidth: 680,
              display: "block",
              borderRadius: 4,
              border: "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Comparison diagram showing fragile manual spreadsheets and chat approvals on the left versus SignalForge automated checks, locked logbook, and two-person PDF on the right"
          >
            {/* Left Side: Today's Broken Way */}
            <rect x="18" y="18" width="384" height="210" rx="5" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.6" strokeDasharray="5 4" />
            <text x="34" y="42" fontSize="11" fontWeight="700" letterSpacing="0.8" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-sans)">
              TODAY · HOW MOST TEAMS STILL WORK
            </text>
            <text x="34" y="64" fontSize="16" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              Fragile spreadsheets &amp; email chases
            </text>

            {[
              { y: 84, t: "1. Copy-paste giant CSVs into Excel by hand" },
              { y: 118, t: "2. Scan thousands of rows by eye (miss spikes)" },
              { y: 152, t: "3. Ask for approval in Slack or email threads" },
              { y: 186, t: "4. Scramble for weeks when an auditor asks why" }
            ].map((row) => (
              <g key={row.y}>
                <rect x="34" y={row.y} width="352" height="26" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-line, #d8cfc0)" />
                <text x="44" y={row.y + 17} fontSize="11.5" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
                  {row.t}
                </text>
              </g>
            ))}

            {/* Center Arrow */}
            <line x1="406" y1="123" x2="432" y2="123" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2.4" />
            <polygon points="436,123 427,117 427,129" fill="var(--sd-rust, #9a4a22)" />

            {/* Right Side: SignalForge Way */}
            <rect x="438" y="18" width="384" height="210" rx="5" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
            <text x="454" y="42" fontSize="11" fontWeight="700" letterSpacing="0.8" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
              WITH SIGNALFORGE · ONE REPEATABLE ENGINE
            </text>
            <text x="454" y="64" fontSize="16" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              Automatic gate, locked logbook &amp; PDF proof
            </text>

            {[
              { y: 84, t: "1. Drop CSV or run 1-line CLI (0 external packages)" },
              { y: 118, t: "2. Computer checks every row in 0.03s (Exit 0 or 2)" },
              { y: 152, t: "3. Hash-chained logbook makes edits impossible" },
              { y: 186, t: "4. Two different specialists stamp & print 1 PDF" }
            ].map((row) => (
              <g key={row.y}>
                <rect x="454" y={row.y} width="352" height="26" rx="3" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1" />
                <text x="464" y={row.y + 17} fontSize="11.5" fontWeight="600" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
                  {row.t}
                </text>
              </g>
            ))}
          </svg>
        </div>
      </Card>

      {/* CHAPTER 1B: PER-STARTUP DEEP BUSINESS PLAYBOOK (ALL 5 STARTUPS) */}
      <Card title="All 5 Startups — Problem, Value, Pricing & Distribution (Pick Any Startup)" kicker="Click any of the five startups below to read its complete plain-English business playbook">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
          {STARTUP_PLAYBOOKS.map((p) => {
            const active = p.id === selectedStartupId;
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => setSelectedStartupId(p.id)}
                aria-pressed={active}
                style={{
                  padding: "7px 13px",
                  borderRadius: 99,
                  border: active ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                  background: active ? "var(--sd-ink, #2b2622)" : "var(--sd-card, #fbf7f0)",
                  color: active ? "var(--sd-paper, #f3ede2)" : "var(--sd-ink, #2b2622)",
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: "pointer"
                }}
              >
                {p.name}
              </button>
            );
          })}
        </div>

        <div
          style={{
            padding: "18px 20px",
            borderRadius: 6,
            border: "1.5px solid var(--sd-ink, #2b2622)",
            background: "var(--sd-sand, #ece4d5)",
            marginBottom: 16
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 10 }}>
            <div>
              <h3 style={{ margin: "0 0 2px", fontFamily: "var(--sd-serif)", fontSize: 22 }}>{activePlaybook.name}</h3>
              <div style={{ fontSize: 13, color: "var(--sd-muted, #5a5047)" }}>{activePlaybook.tagline} · Buyer: <strong>{activePlaybook.buyer}</strong></div>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <StatusTag kind="illustrative">{activePlaybook.failureCost}</StatusTag>
              <StatusTag kind="public">{activePlaybook.pilotPrice}</StatusTag>
            </div>
          </div>

          <div className="sfs-grid-2" style={{ gap: 14 }}>
            <div style={{ background: "var(--sd-card, #fbf7f0)", padding: "12px 14px", borderRadius: 4, border: "1px solid var(--sd-line, #d8cfc0)" }}>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-rust, #9a4a22)", marginBottom: 4 }}>1. THE PROBLEM IT SOLVES</div>
              <p style={{ margin: "0 0 10px", fontSize: 13.5, lineHeight: 1.55 }}>{activePlaybook.problem}</p>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-rust, #9a4a22)", marginBottom: 4 }}>2. WHY IT IS HARD</div>
              <p style={{ margin: 0, fontSize: 13.5, lineHeight: 1.55, color: "var(--sd-muted, #5a5047)" }}>{activePlaybook.whyHard}</p>
            </div>

            <div style={{ background: "var(--sd-card, #fbf7f0)", padding: "12px 14px", borderRadius: 4, border: "1px solid var(--sd-line, #d8cfc0)" }}>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-ink, #2b2622)", marginBottom: 4 }}>3. UNIQUE VALUE PROPOSITION</div>
              <p style={{ margin: "0 0 10px", fontSize: 13.5, lineHeight: 1.55 }}>{activePlaybook.uniqueValue}</p>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-ink, #2b2622)", marginBottom: 4 }}>4. WHY ANYONE SHOULD CARE</div>
              <p style={{ margin: 0, fontSize: 13.5, lineHeight: 1.55, color: "var(--sd-muted, #5a5047)" }}>{activePlaybook.whyCare}</p>
            </div>

            <div style={{ background: "var(--sd-card, #fbf7f0)", padding: "12px 14px", borderRadius: 4, border: "1px solid var(--sd-line, #d8cfc0)" }}>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-ink, #2b2622)", marginBottom: 4 }}>5. HOW IT MAKES MONEY</div>
              <p style={{ margin: 0, fontSize: 13.5, lineHeight: 1.55 }}>{activePlaybook.monetization}</p>
            </div>

            <div style={{ background: "var(--sd-card, #fbf7f0)", padding: "12px 14px", borderRadius: 4, border: "1px solid var(--sd-line, #d8cfc0)" }}>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-ink, #2b2622)", marginBottom: 4 }}>6. DISTRIBUTION CHANNELS</div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13.5, lineHeight: 1.6 }}>
                {activePlaybook.channels.map((ch) => (
                  <li key={ch}>{ch}</li>
                ))}
              </ul>
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
            <Button size="sm" variant="primary" onClick={() => onNavigate(activePlaybook.id)}>
              Open {activePlaybook.name} Live Desk →
            </Button>
            <Button size="sm" variant="secondary" onClick={() => downloadStartupBrief(activePlaybook)}>
              Download {activePlaybook.name} 1-Page Brief (PDF)
            </Button>
          </div>
        </div>

        {/* ALL-5 SIDE-BY-SIDE GTM SUMMARY TABLE */}
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13, textAlign: "left" }}>
            <thead>
              <tr style={{ borderBottom: "1.5px solid var(--sd-ink, #2b2622)", background: "var(--sd-sand, #ece4d5)" }}>
                <th style={{ padding: "8px 10px" }}>Startup</th>
                <th style={{ padding: "8px 10px" }}>Primary Buyer</th>
                <th style={{ padding: "8px 10px" }}>Stakes (1 Mistake)</th>
                <th style={{ padding: "8px 10px" }}>#1 Distribution Channel</th>
              </tr>
            </thead>
            <tbody>
              {STARTUP_PLAYBOOKS.map((p) => (
                <tr
                  key={p.id}
                  onClick={() => setSelectedStartupId(p.id)}
                  style={{
                    borderBottom: "1px solid var(--sd-line, #d8cfc0)",
                    cursor: "pointer",
                    background: p.id === selectedStartupId ? "var(--sd-sand, #ece4d5)" : "transparent"
                  }}
                >
                  <td style={{ padding: "8px 10px", fontWeight: 700, fontFamily: "var(--sd-serif)" }}>{p.name}</td>
                  <td style={{ padding: "8px 10px" }}>{p.buyer.split(",")[0]}</td>
                  <td style={{ padding: "8px 10px", fontFamily: "var(--sd-mono)", color: "var(--sd-rust, #9a4a22)" }}>{p.failureCost}</td>
                  <td style={{ padding: "8px 10px" }}>{p.channels[0]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* CHAPTER 2: WHY THIS IS DIFFICULT */}
      <section>
        <h2 style={{ margin: "0 0 14px", fontFamily: "var(--sd-serif)" }}>2. Why is this problem actually hard?</h2>
        <div className="sfs-grid-2">
          {HARD_REASONS.map((r) => (
            <Card key={r.num} number={r.num} kicker={r.kicker} title={r.title}>
              <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6, color: "var(--sd-muted, #5a5047)" }}>{r.text}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* CHAPTER 3: UNIQUE VALUE PROPOSITION & WHY ANYONE SHOULD CARE */}
      <section className="sfs-grid-2">
        <Card title="3. Our Unique Advantage (Why we win)" kicker="Build once, protect five regulated industries">
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 14, lineHeight: 1.75 }}>
            <li>
              <strong>Zero external Python packages:</strong> Nothing breaks when an upstream library updates, and IT/security teams can approve offline factory or hospital installs in days instead of months.
            </li>
            <li>
              <strong>One shared core, five vertical desks:</strong> 80% of the hard plumbing (multi-company Postgres 16 RLS, SHA-256 logbook, self-approval 403 block, PDF builder) is built once and shared across robotics, finance, sensors, medical hardware, and clinical trials.
            </li>
            <li>
              <strong>Offline auditor verification:</strong> Any auditor can drop our exported JSON file into <code>#security</code> and mathematically verify the chain without trusting our cloud.
            </li>
          </ul>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
            <Button size="sm" variant="primary" onClick={() => onNavigate("sandbox")}>
              Try Live CSV Sandbox →
            </Button>
            <Button size="sm" variant="secondary" onClick={() => onNavigate("showcase")}>
              See All 5 Products →
            </Button>
          </div>
        </Card>

        <Card title="4. Why should any buyer care? (The payback math)" kicker="Cost of one missed mistake vs. one full year of SignalForge ($k)">
          <BarChart
            title="Illustrative cost of a single failure vs. annual pilot ($ thousands)"
            unit="$k"
            max={300}
            ticks={[0, 75, 150, 225, 300]}
            axisTitle="US Dollars ($ thousands)"
            bars={[
              { label: "1 clinical privacy breach / delay", value: 280, status: "illustrative", example: true },
              { label: "1 factory robot recall / halt", value: 195, status: "illustrative", example: true },
              { label: "1 delayed audit / restatement", value: 140, status: "illustrative", example: true },
              { label: "1 spoiled cold-room batch", value: 65, status: "illustrative", example: true },
              { label: "1 year of SignalForge Pilot", value: 21.6, status: "public" }
            ]}
          />
        </Card>
      </section>

      {/* CHAPTER 4: HOW WE MAKE MONEY */}
      <StepChain
        title="5. How we make money — simple land-and-expand pricing"
        showTitle
        steps={[
          { title: "$0 Open Core", text: "Engineers install the zero-dep CLI free and run local checks in 10 seconds.", kind: "sourced" },
          { title: "$1,800/mo Pilot", text: "One site, one product, 21 days to hand a real two-person PDF to an auditor.", kind: "sourced" },
          { title: "$4,500/mo Platform", text: "Expand to all 5 desks, unlimited sites, and Postgres 16 multi-company isolation.", kind: "reading" },
          { title: "Annual Air-Gap", text: "Custom site rules, on-prem Docker/K8s support, and quarterly audit reviews.", kind: "decides" }
        ]}
      />

      {/* CHAPTER 5: DISTRIBUTION CHANNELS FLYWHEEL SVG */}
      <Card title="6. Distribution Channels — How customers actually find and adopt us" kicker="Four compounding channels that do not depend on expensive ad spend">
        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 840 168"
            width="100%"
            style={{
              minWidth: 680,
              display: "block",
              borderRadius: 4,
              border: "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Four customer distribution channels: Open-Source CLI, Auditor PDF Word-of-Mouth, Live 90-Second Sandbox Demos, and Hardware/Lab/ERP Partners"
          >
            {[
              { x: 18, num: "CH 1", title: "Open-Source CLI", sub1: "Zero-dep pip install", sub2: "Developers pull into CI" },
              { x: 224, num: "CH 2", title: "Auditor PDF Loop", sub1: "Every PDF shows proof", sub2: "Auditors recommend it" },
              { x: 430, num: "CH 3", title: "Live CSV Sandbox", sub1: "No login · drop 1 CSV", sub2: "90-sec demo closes pilot" },
              { x: 636, num: "CH 4", title: "System Partners", sub1: "Robot integrators, CPAs,", sub2: "CROs & test labs resell" }
            ].map((ch, idx) => (
              <g key={ch.num}>
                {idx > 0 && (
                  <>
                    <line x1={ch.x - 18} y1="84" x2={ch.x - 2} y2="84" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2" />
                    <polygon points={`${ch.x},84 ${ch.x - 7},79 ${ch.x - 7},89`} fill="var(--sd-rust, #9a4a22)" />
                  </>
                )}
                <rect x={ch.x} y="22" width="186" height="124" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
                <rect x={ch.x} y="22" width="186" height="24" rx="4" fill="var(--sd-ink, #2b2622)" />
                <text x={ch.x + 12} y="38" fontSize="10" fontWeight="700" fill="var(--sd-card, #fbf7f0)" fontFamily="var(--sd-mono)">
                  {ch.num}
                </text>
                <text x={ch.x + 12} y="72" fontSize="14" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
                  {ch.title}
                </text>
                <text x={ch.x + 12} y="98" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {ch.sub1}
                </text>
                <text x={ch.x + 12} y="116" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {ch.sub2}
                </text>
              </g>
            ))}
          </svg>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 14 }}>
          <Button variant="primary" onClick={downloadBrief}>
            Download Plain-English Business Brief (PDF)
          </Button>
          <Button variant="secondary" onClick={() => onNavigate("pricing")}>
            Build 21-Day Pilot Scope →
          </Button>
        </div>
      </Card>

      <BoundaryNote id="story-boundary">
        <strong>Honest business note:</strong> Cost-of-failure bars above are illustrative industry ranges to explain the payback logic; every team should measure their own exact hours saved during a 21-day side-by-side pilot.
      </BoundaryNote>
    </>
  );
}
