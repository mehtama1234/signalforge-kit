import React from "react";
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
