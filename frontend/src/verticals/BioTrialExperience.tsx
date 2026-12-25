import React, { useMemo, useState } from "react";
import { Button, Card, DotTimeline, StatusTag, Table, UnitSquares } from "@mehtama1234/signal-desk-ui";

export interface BioTrialProps {
  blocked: boolean;
  stampsCount: number;
  onChangeState: (blocked: boolean, summary: string, failedRows: number, csvText: string) => void;
}

const DEFAULT_RAW = `patient_name,birth_date,lab_score,result
Test Patient,1981-04-12,96.4,pass
Sample Patient,1974-09-03,94.1,pass
Demo Patient,1989-11-22,98.0,pass`;

const LEAKY_RAW = `patient_name,birth_date,contact_email,ssn,lab_score,result
Test Patient,1981-04-12,test.patient@example.com,123-45-6789,96.4,pass
Sample Patient,1974-09-03,sample.patient@example.com,987-65-4321,94.1,pass
Demo Patient,1989-11-22,demo.patient@example.com,555-01-9988,98.0,pass`;

const STUDY_SITES = [
  { id: "site04", name: "Heart Study · Site 04 (Boston)", prefix: "BOS", enrolled: 16 },
  { id: "site11", name: "Oncology Phase II · Site 11 (Zurich)", prefix: "ZRH", enrolled: 24 },
  { id: "site08", name: "Neuro Registry · Site 08 (Toronto)", prefix: "TOR", enrolled: 12 }
];

export function BioTrialExperience({ blocked, stampsCount, onChangeState }: BioTrialProps) {
  const [siteId, setSiteId] = useState("site04");
  const [rawText, setRawText] = useState(DEFAULT_RAW);
  const [wallBlocked, setWallBlocked] = useState(blocked);

  const studySite = STUDY_SITES.find((s) => s.id === siteId) || STUDY_SITES[0];

  const analysis = useMemo(() => {
    const lines = rawText.trim().split(/\r?\n/).filter(Boolean);
    const dataLines = lines.slice(1);
    const emails = (rawText.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) || []).length;
    const ssns = (rawText.match(/\b\d{3}-\d{2}-\d{4}\b/g) || []).length;
    const dobs = (rawText.match(/\b\d{4}-\d{2}-\d{2}\b/g) || []).length;
    const names = dataLines.length;

    const cleanRows = dataLines.map((ln, idx) => {
      const parts = ln.split(",").map((p) => p.trim());
      const score = parts[parts.length - 2] || "95.0";
      const res = parts[parts.length - 1] || "pass";
      return {
        id: `${studySite.prefix}-0${481 + idx}`,
        dob: "[REMOVED]",
        score,
        result: res
      };
    });
    const cleanCsv = ["subject_id,birth_date,lab_score,status", ...cleanRows.map((r) => `${r.id},${r.dob},${r.score},${r.result}`)].join("\n");
    return { names, dobs, emails, ssns, cleanRows, cleanCsv, totalStripped: names + dobs + emails + ssns };
  }, [rawText, studySite.prefix]);

  const sendClean = () => {
    setWallBlocked(false);
    onChangeState(
      false,
      `Clean file saved: wiped ${analysis.totalStripped} private items on your laptop (0 private bytes sent).`,
      0,
      analysis.cleanCsv
    );
  };

  const sendRawBlocked = (useLeaky = false) => {
    const payload = useLeaky ? LEAKY_RAW : rawText;
    if (useLeaky) setRawText(LEAKY_RAW);
    setWallBlocked(true);
    onChangeState(
      true,
      `Blocked at Privacy Wall: raw patient names${useLeaky ? ", emails, and SSNs" : ""} stopped before saving.`,
      analysis.cleanRows.length || 3,
      payload
    );
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. MULTI-SITE STUDY SWITCHER + FOUR PLAIN-WORD PRIVACY STEPS */}
      <Card title={studySite.name} kicker="Switch clinical site · Private patient details never leave your laptop">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          {STUDY_SITES.map((s) => {
            const active = s.id === siteId;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => setSiteId(s.id)}
                aria-pressed={active}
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
                {s.name}
              </button>
            );
          })}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10, marginBottom: 14 }}>
          {[
            { step: "1. On your laptop", state: `${analysis.totalStripped} ITEMS WIPED`, ok: true, detail: `${analysis.names} names · ${analysis.dobs} birth dates` },
            {
              step: "2. Privacy wall",
              state: wallBlocked ? "BLOCKED RAW FILE" : "0 PRIVATE BYTES",
              ok: !wallBlocked,
              detail: wallBlocked ? "Stopped names/SSNs" : "Safe to save"
            },
            {
              step: "3. Study vault",
              state: wallBlocked ? "WRITE HELD" : "LOCKED RECORD",
              ok: !wallBlocked,
              detail: wallBlocked ? "Nothing written" : `${analysis.cleanRows.length} clean rows saved`
            },
            {
              step: "4. Human review",
              state: stampsCount >= 2 ? "2 OF 2 SIGNED" : "WAITING ON PEOPLE",
              ok: !wallBlocked,
              detail: `${stampsCount} of 2 signed`
            }
          ].map((g) => (
            <div
              key={g.step}
              style={{
                padding: "10px 12px",
                borderRadius: 6,
                border: g.ok ? "1px solid var(--sd-rule, #dccfba)" : "3px double var(--sd-rust, #9a4a22)",
                background: g.ok ? "var(--sd-sand, #ece4d5)" : "rgba(154, 74, 34, 0.10)"
              }}
            >
              <div style={{ fontFamily: "var(--sd-mono)", fontSize: 11, color: "var(--sd-muted)" }}>{g.step}</div>
              <div style={{ fontWeight: 700, fontSize: 13.5, margin: "3px 0", color: g.ok ? "var(--sd-ink)" : "var(--sd-rust, #9a4a22)" }}>{g.state}</div>
              <div style={{ fontFamily: "var(--sd-mono)", fontSize: 11, color: "var(--sd-muted)" }}>{g.detail}</div>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Button variant="primary" onClick={sendClean}>
            Send Clean File (Names Removed)
          </Button>
          <Button onClick={() => sendRawBlocked(false)}>Try Sending Raw Names (Watch Wall Block It)</Button>
          <Button onClick={() => sendRawBlocked(true)}>Test Email &amp; SSN Leak Block</Button>
          <Button
            variant="secondary"
            onClick={() => {
              const a = document.createElement("a");
              a.href = URL.createObjectURL(new Blob([analysis.cleanCsv], { type: "text/csv" }));
              a.download = `${studySite.id}_deidentified.csv`;
              a.click();
            }}
          >
            Download Clean CSV
          </Button>
        </div>
      </Card>

      {/* 2. THREE-STAGE VISUAL PRIVACY PIPELINE DIAGRAM */}
      <Card title="How private details get stopped before reaching the server" kicker="Two layers of protection">
        <svg viewBox="0 0 880 132" width="100%" role="img" aria-label="Three-stage privacy flow from laptop scrubber to server privacy wall to locked study vault" style={{ display: "block" }}>
          <rect x="2" y="2" width="876" height="128" rx="6" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
          {/* Stage 1: Laptop */}
          <rect x="24" y="24" width="236" height="84" rx="6" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.5" />
          <text x="142" y="50" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="14" fontWeight="700" fill="var(--sd-ink)">
            1. Your Laptop (Browser)
          </text>
          <text x="142" y="72" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="11" fill="var(--sd-muted)">
            Wipes {analysis.names} names, {analysis.dobs} birth dates
          </text>
          <text x="142" y="90" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fill="var(--sd-muted)">
            {analysis.emails} emails · {analysis.ssns} SSNs found
          </text>

          <line x1="260" y1="66" x2="318" y2="66" stroke="var(--sd-ink)" strokeWidth="1.8" />
          <polygon points="318,61 328,66 318,71" fill="var(--sd-ink)" />

          {/* Stage 2: Privacy Wall */}
          <rect
            x="328"
            y="24"
            width="236"
            height="84"
            rx="6"
            fill={wallBlocked ? "rgba(154, 74, 34, 0.14)" : "var(--sd-card, #fbf7f0)"}
            stroke={wallBlocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
            strokeWidth={wallBlocked ? "2.6" : "1.5"}
          />
          <text x="446" y="50" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="14" fontWeight="700" fill={wallBlocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"}>
            2. Server Privacy Wall
          </text>
          <text x="446" y="72" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="11" fill={wallBlocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
            {wallBlocked ? "STOPPED — RAW NAMES SEEN" : "PASSED — 0 PRIVATE BYTES"}
          </text>
          <text x="446" y="90" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fill="var(--sd-muted)">
            Rejects any uncleaned file
          </text>

          <line x1="564" y1="66" x2="622" y2="66" stroke={wallBlocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"} strokeWidth="1.8" strokeDasharray={wallBlocked ? "4 4" : undefined} />
          <polygon points="622,61 632,66 622,71" fill={wallBlocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"} />

          {/* Stage 3: Locked Vault */}
          <rect
            x="632"
            y="24"
            width="224"
            height="84"
            rx="6"
            fill="var(--sd-sand, #ece4d5)"
            stroke="var(--sd-ink, #2b2622)"
            strokeWidth="1.5"
            strokeDasharray={wallBlocked ? "5 4" : undefined}
          />
          <text x="744" y="50" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="14" fontWeight="700" fill="var(--sd-ink)">
            3. Locked Study Vault
          </text>
          <text x="744" y="72" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="11" fill="var(--sd-muted)">
            {wallBlocked ? "NOTHING WRITTEN" : `${analysis.cleanRows.length} CLEAN ROWS SEALED`}
          </text>
          <text x="744" y="90" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fill="var(--sd-muted)">
            Ready for Study Lead sign-off
          </text>
        </svg>
      </Card>

      {/* 3. LIVE INTERACTIVE SIDE-BY-SIDE SCRUBBER */}
      <div className="sfs-grid-2">
        <Card title="1. Raw clinic file (stays on your laptop)" kicker="Try editing or pasting a name, email, or SSN">
          <textarea
            aria-label="Raw clinic patient rows"
            rows={5}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            style={{
              width: "100%",
              boxSizing: "border-box",
              fontFamily: "var(--sd-mono)",
              fontSize: 12.5,
              padding: 10,
              borderRadius: 6,
              border: "1px solid var(--sd-rule)",
              background: "var(--sd-card)",
              color: "var(--sd-ink, #2b2622)"
            }}
          />
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
            <StatusTag kind="illustrative">{analysis.names} names spotted</StatusTag>
            <StatusTag kind="illustrative">{analysis.dobs} birth dates</StatusTag>
            {analysis.emails > 0 && <StatusTag kind="illustrative">{analysis.emails} emails</StatusTag>}
            {analysis.ssns > 0 && <StatusTag kind="illustrative">{analysis.ssns} SSNs</StatusTag>}
          </div>
        </Card>

        <Card title="2. Clean file sent to the vault" kicker="Every private detail replaced automatically">
          <div className="sfs-mono-box" style={{ minHeight: 112 }}>
            {wallBlocked
              ? "BLOCKED AT PRIVACY WALL:\nRaw patient names, emails, or SSNs were detected.\nNothing was saved to the study vault."
              : analysis.cleanCsv}
          </div>
          <div style={{ marginTop: 10 }}>
            <StatusTag kind={wallBlocked ? "illustrative" : "public"}>
              {wallBlocked ? "STOPPED · ZERO PRIVATE DATA SAVED" : "CLEAN · READY TO SEAL"}
            </StatusTag>
          </div>
        </Card>
      </div>

      {/* 4. COHORT UNIT SQUARES + WEEKLY DOT TIMELINE */}
      <div className="sfs-grid-2">
        <Card title={`${studySite.enrolled} patients in this study group`} kicker="One square = one patient">
          <UnitSquares
            title={`${studySite.enrolled} enrolled patients in ${studySite.name}`}
            unit={["patient", "patients"]}
            groups={
              wallBlocked
                ? [
                    { label: "Already clean in vault", count: studySite.enrolled - 3, kind: "filled" },
                    { label: "Held at privacy wall", count: 3, kind: "missing" }
                  ]
                : [
                    { label: "Clean & locked in vault", count: studySite.enrolled - 1, kind: "filled" },
                    { label: "Waiting on Study Lead", count: 1, kind: "outline" }
                  ]
            }
          />
        </Card>

        <Card title="Clean patient files received each week" kicker="Dashed dot = week has not closed yet">
          <DotTimeline
            title="Clean patient files saved by week"
            unit={["patient", "patients"]}
            periods={[
              { label: "Wk 1", longLabel: "Week 1", count: 2 },
              { label: "Wk 2", longLabel: "Week 2", count: 3 },
              { label: "Wk 3", longLabel: "Week 3", count: 4 },
              { label: "Wk 4", longLabel: "Week 4", count: 3 },
              { label: "Wk 5", longLabel: "Week 5", count: wallBlocked ? 1 : 4 },
              { label: "Wk 6", longLabel: "Week 6 (open)", count: null }
            ]}
          />
        </Card>
      </div>

      {/* 5. CLEAN VAULT PREVIEW TABLE */}
      <Card title="What the research team actually sees" kicker="Zero names, zero birth dates">
        <Table
          caption="De-identified study rows in the locked vault"
          rowKey={(r) => r.id}
          columns={[
            { key: "id", header: "Code ID", primary: true },
            { key: "dob", header: "Birth Date", tone: "label" },
            { key: "score", header: "Lab Score", tone: "number", align: "end" },
            { key: "result", header: "Check", tone: "label" }
          ]}
          rows={analysis.cleanRows}
        />
      </Card>
    </div>
  );
}
