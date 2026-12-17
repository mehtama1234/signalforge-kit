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

const VERTICALS = [
  { id: "robosafe", label: "RoboSafe · Robots", file: "wrist_test.csv", rule: "torque <= 150 N", failLine: "ROW 14: J2_torque=184.2 N > 150.0 N (EXIT 2 · RELEASE BLOCKED)" },
  { id: "finaudit", label: "FinAudit · Books", file: "q4_ledger.csv", rule: "bank_diff == $0.00", failLine: "ROW 4020: wire_gap=-$0.01 != $0.00 (EXIT 2 · CLOSE HALTED)" },
  { id: "iot", label: "IoT QC · Sensors", file: "room_nodes.csv", rule: "drift <= 2.0%", failLine: "NODE-02: temp_drift=+4.8% > 2.0% (EXIT 2 · NODE QUARANTINED)" },
  { id: "medreg", label: "MedReg · Patch", file: "thermal_run.csv", rule: "skin_temp < 41.0 C", failLine: "REQ-002: peak_temp=43.6 C >= 41.0 C (EXIT 2 · FOLDER LOCKED)" },
  { id: "biotrial", label: "BioTrial · Studies", file: "site_export.csv", rule: "raw_phi == 0 bytes", failLine: "COL subject_name: raw patient name detected (EXIT 2 · UPLOAD REJECTED)" }
];

export function ToolchainPage() {
  const [verticalId, setVerticalId] = useState("robosafe");
  const [emitJunit, setEmitJunit] = useState(true);
  const [emitPdf, setEmitPdf] = useState(true);
  const [simulateFail, setSimulateFail] = useState(false);
  const [copied, setCopied] = useState(false);

  const v = VERTICALS.find((item) => item.id === verticalId) || VERTICALS[0];

  const cliCommand = [
    `signalforge gate --vertical ${v.id} --input ${v.file}`,
    emitJunit ? `--junit reports/${v.id}.xml` : "",
    emitPdf ? `--pdf reports/${v.id}_cert.pdf` : ""
  ]
    .filter(Boolean)
    .join(" ");

  const pythonSnippet = `from signalforge import check_file, seal_run

result = check_file("${v.id}", "${v.file}")
if not result.passed:
    raise SystemExit(2)  # Stops CI build automatically
receipt = seal_run(result)
print("SHA-256 Seal:", receipt.sha256)`;

  const copyCmd = () => {
    if (navigator.clipboard) {
      void navigator.clipboard.writeText(cliCommand);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <>
      <OpeningBand
        kicker="TOOLCHAIN & DEVELOPER WORKTOOLS · CLI · PYTHON SDK · CI/CD GATE"
        title={
          <>
            Plug one command into CI, <em>stop bad builds automatically</em>
          </>
        }
        dek="Every SignalForge product runs from the exact same zero-dependency command-line tool and Python SDK. No cloud account required to run checks on a laptop or inside an air-gapped factory build server."
        readFirstHref="#toolchain-boundary"
        value="Exit 0 / 2"
        condition="Standard machine exit codes — 0 lets the build ship, 2 halts the pipeline and writes the exact failing row."
        tag={<StatusTag kind="public">ZERO EXTERNAL PYPI DEPS</StatusTag>}
        scale={{ value: 100, max: 100 }}
        scaleNote="Runs on Python 3.11+ standard library alone — zero third-party packages to audit or break."
        doesNotEstablish={[
          "Does not push code or flash hardware by itself — it only returns Exit 0 (pass) or Exit 2 (stop) to your build pipeline."
        ]}
      />

      <StatStrip
        items={[
          { label: "External runtime deps", value: "0" },
          { label: "Typical CLI check time", value: "29.5 ms" },
          { label: "Exit code on rule break", value: "Exit 2" },
          { label: "Built-in report outputs", value: "PDF · XML · JSON" }
        ]}
      />

      {/* END-TO-END DEVELOPER PIPELINE CUTAWAY SVG */}
      <Card title="How the developer toolchain connects to the auditor desk" kicker="End-to-end architecture · From laptop git push to signed PDF">
        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 840 204"
            width="100%"
            style={{
              minWidth: 680,
              display: "block",
              borderRadius: 4,
              border: "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Developer toolchain flow from Git push through SignalForge CLI gate to Exit 0 pass or Exit 2 stop and Two-Person PDF sign-off"
          >
            <text x="18" y="23" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              END-TO-END WORKTOOL FLOW · SAME ENGINE IN TERMINAL, CI/CD, AND WEB DESK
            </text>

            {/* Stage 1: Git Push / Data File */}
            <rect x="18" y="44" width="150" height="84" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
            <text x="30" y="67" fontSize="12" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              1. File or Git Push
            </text>
            <text x="30" y="86" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              CSV telemetry, ledger,
            </text>
            <text x="30" y="101" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              or lab trace drops in
            </text>
            <text x="30" y="118" fontSize="9.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
              {v.file}
            </text>

            {/* Arrow 1 -> 2 */}
            <line x1="168" y1="86" x2="208" y2="86" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
            <polygon points="210,86 202,81 202,91" fill="var(--sd-ink, #2b2622)" />

            {/* Stage 2: signalforge gate */}
            <rect x="212" y="44" width="182" height="84" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
            <text x="224" y="67" fontSize="12" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              2. signalforge gate
            </text>
            <text x="224" y="86" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              Checks every row against
            </text>
            <text x="224" y="101" fontSize="10.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
              {v.rule}
            </text>
            <text x="224" y="118" fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              Zero PyPI · 29.5 ms
            </text>

            {/* Split Arrows from Stage 2 */}
            {/* Upper path: Exit 0 Pass */}
            <path d="M 394 70 L 434 70" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" fill="none" />
            <polygon points="436,70 428,65 428,75" fill="var(--sd-ink, #2b2622)" />
            <rect x="438" y="42" width="170" height="54" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
            <text x="450" y="63" fontSize="11.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
              EXIT 0 · PASS
            </text>
            <text x="450" y="81" fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              Seals SHA-256 + JUnit XML
            </text>

            {/* Lower path: Exit 2 Stop */}
            <path d="M 394 106 L 414 106 L 414 150 L 434 150" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.8" strokeDasharray="4 3" fill="none" />
            <polygon points="436,150 428,145 428,155" fill="var(--sd-rust, #9a4a22)" />
            <rect x="438" y="124" width="384" height="56" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2" strokeDasharray="5 3" />
            <text x="450" y="146" fontSize="11.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
              EXIT 2 · HARD STOP (BLOCKS MERGE &amp; FIRES WEBHOOK)
            </text>
            <text x="450" y="165" fontSize="10" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
              Prints exact failing row, seals the failure in the logbook, and prevents release.
            </text>

            {/* Arrow Exit 0 -> Stage 3: Two-Person Desk */}
            <line x1="608" y1="69" x2="646" y2="69" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
            <polygon points="648,69 640,64 640,74" fill="var(--sd-ink, #2b2622)" />
            <rect x="650" y="42" width="172" height="54" rx="4" fill="var(--sd-ink, #2b2622)" />
            <text x="662" y="63" fontSize="11.5" fontWeight="700" fill="var(--sd-card, #fbf7f0)" fontFamily="var(--sd-serif)">
              3. Two-Person PDF
            </text>
            <text x="662" y="81" fontSize="10" fill="var(--sd-sand, #ece4d5)" fontFamily="var(--sd-sans)">
              2 specialists stamp &amp; print
            </text>
          </svg>
        </div>
      </Card>

      {/* INTERACTIVE LIVE CLI & SDK BUILDER */}
      <Card title="Interactive CLI & Python SDK Command Builder" kicker="Pick your product and test a live Exit 0 vs. Exit 2 run">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          {VERTICALS.map((item) => {
            const active = item.id === verticalId;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setVerticalId(item.id)}
                style={{
                  padding: "6px 12px",
                  borderRadius: 99,
                  border: active ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                  background: active ? "var(--sd-ink, #2b2622)" : "var(--sd-card, #fbf7f0)",
                  color: active ? "var(--sd-paper, #f3ede2)" : "var(--sd-ink, #2b2622)",
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: "pointer"
                }}
              >
                {item.label}
              </button>
            );
          })}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 16, alignItems: "center", marginBottom: 14, fontSize: 13 }}>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
            <input type="checkbox" checked={emitJunit} onChange={(e) => setEmitJunit(e.target.checked)} />
            Write JUnit XML (for GitHub Actions)
          </label>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
            <input type="checkbox" checked={emitPdf} onChange={(e) => setEmitPdf(e.target.checked)} />
            Generate sealed PDF handout
          </label>
          <Button size="sm" variant={simulateFail ? "primary" : "secondary"} onClick={() => setSimulateFail((s) => !s)}>
            {simulateFail ? "Show passing run (Exit 0)" : "Simulate rule breach (Exit 2)"}
          </Button>
          <Button size="sm" variant="secondary" onClick={copyCmd}>
            {copied ? "Copied ✓" : "Copy CLI command"}
          </Button>
        </div>

        <div className="sfs-grid-2">
          <div>
            <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-muted)", marginBottom: 6 }}>
              TERMINAL COMMAND &amp; LIVE OUTPUT
            </div>
            <div className="sfs-mono-box">
              {`$ ${cliCommand}\n\n`}
              {simulateFail
                ? `[SIGNALFORGE] Checking ${v.file} against ${v.rule}...\n[FAIL] ${v.failLine}\n[SEAL] sha256=e91f8c42a0...b71c (saved to locked logbook)\n$ echo $?\n2`
                : `[SIGNALFORGE] Checking ${v.file} against ${v.rule}...\n[PASS] All rows inside safe limits (29.5 ms)\n[SEAL] sha256=0015cb6af7...f7ea (chained to prior record)\n${emitJunit ? `[XML]  Wrote reports/${v.id}.xml\n` : ""}${emitPdf ? `[PDF]  Wrote reports/${v.id}_cert.pdf\n` : ""}$ echo $?\n0`}
            </div>
          </div>

          <div>
            <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.06em", color: "var(--sd-muted)", marginBottom: 6 }}>
              PYTHON SDK (ZERO EXTERNAL PACKAGES)
            </div>
            <div className="sfs-mono-box">{pythonSnippet}</div>
          </div>
        </div>
      </Card>

      <StepChain
        title="From fresh machine to automated CI gate in four steps"
        showTitle
        steps={[
          { title: "Install once", text: "pip install signalforge-kit (zero external dependencies pulled).", kind: "sourced" },
          { title: "Test 1 real file", text: "Run signalforge gate on a real CSV from your site in 30 ms.", kind: "sourced" },
          { title: "Add to CI", text: "Drop the 1-line command into GitHub Actions, GitLab, or Jenkins.", kind: "reading" },
          { title: "Two-person PDF", text: "Specialists stamp the passing run and hand the PDF to auditors.", kind: "decides" }
        ]}
      />

      <BoundaryNote id="toolchain-boundary">
        <strong>Honest toolchain scope:</strong> The CLI and SDK verify uploaded files and enforce machine exit codes deterministically; your team still owns hardware wiring, test bench calibration, and final licensed human sign-off.
      </BoundaryNote>
    </>
  );
}
