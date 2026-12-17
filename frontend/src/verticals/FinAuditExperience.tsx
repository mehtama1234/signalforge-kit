import React, { useMemo, useState } from "react";
import { Button, Card, StatusTag } from "@mehtama1234/signal-desk-ui";
import { Waterfall } from "@mehtama1234/signal-desk-ui/charts";
import {
  AreaControls,
  CauseBar,
  CloseFlow,
  EvidencePacket,
  FigureRow,
  MatchTable,
  SignOffLadder
} from "@mehtama1234/signal-desk-ui/finance";

export type FinScenario = "clean" | "penny_gap" | "duplicate_id" | "unmatched_wire";

export interface FinAuditProps {
  hasGap: boolean;
  latestSha: string;
  stampsCount: number;
  onChangeBreach: (blocked: boolean, summary: string, failedRows: number, csvText: string) => void;
}

interface EntityProfile {
  id: string;
  name: string;
  period: string;
  bankRef: string;
  erpRef: string;
  packetCode: string;
  openingK: number;
  receiptsK: number;
  payrollK: number;
  vendorsK: number;
  leaseK: number;
}

const ENTITIES: EntityProfile[] = [
  { id: "us-opco", name: "US Operating Co", period: "FY2026 Q4", bankRef: "SVB-US-Q4", erpRef: "NETSUITE-GL-400", packetCode: "CLOSE-US-Q4-2026", openingK: 1240, receiptsK: 412, payrollK: -143, vendorsK: -152, leaseK: -19 },
  { id: "eu-sub", name: "EU Subsidiary", period: "FY2026 Q4", bankRef: "DB-EU-Q4", erpRef: "SAP-EU-210", packetCode: "CLOSE-EU-Q4-2026", openingK: 680, receiptsK: 245, payrollK: -94, vendorsK: -81, leaseK: -12 },
  { id: "holdco", name: "Parent Holding Co", period: "FY2026 Annual", bankRef: "JPM-HOLD-26", erpRef: "NETSUITE-CONSOL", packetCode: "CLOSE-HOLD-FY2026", openingK: 2450, receiptsK: 620, payrollK: -185, vendorsK: -210, leaseK: -35 }
];

function downloadText(filename: string, content: string, mime: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: mime }));
  a.download = filename;
  a.click();
}

export function FinAuditExperience({ hasGap, latestSha, stampsCount, onChangeBreach }: FinAuditProps) {
  const [entityId, setEntityId] = useState<string>("us-opco");
  const [scenario, setScenario] = useState<FinScenario>(hasGap ? "penny_gap" : "clean");

  const entity = useMemo(() => ENTITIES.find((e) => e.id === entityId) || ENTITIES[0], [entityId]);
  const endingK = entity.openingK + entity.receiptsK + entity.payrollK + entity.vendorsK + entity.leaseK;

  const model = useMemo(() => {
    if (scenario === "penny_gap") {
      return {
        blocked: true,
        bankTotal: "$314,335.75",
        erpTotal: "$314,335.74",
        matchedCount: "3 of 4",
        varianceText: "-$0.01",
        varianceCents: 1,
        causePer: 0.002,
        causeConfirmed: true,
        causes: [{ value: 1, label: "Rounding gap on TX-4020 (1 cent)" }],
        rows: [
          { row: "TX-4018 · Payroll ACH", values: ["$142,500.00", "$142,500.00"], result: "Matched", figures: true },
          { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
          { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.24"], result: "Differs by -$0.01 · HELD", differs: true, figures: true },
          { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
        ],
        blockReason: "TX-4020 1-cent mismatch (-$0.01) breaks the exact $0.00 close rule."
      };
    }
    if (scenario === "duplicate_id") {
      return {
        blocked: true,
        bankTotal: "$402,656.25",
        erpTotal: "$314,335.75",
        matchedCount: "3 of 5",
        varianceText: "$88,320.50",
        varianceCents: 8832050,
        causePer: 180,
        causeConfirmed: true,
        causes: [{ value: 88320, label: "Duplicate wire ID TX-4019 posted twice ($88,320.50)" }],
        rows: [
          { row: "TX-4018 · Payroll ACH", values: ["$142,500.00", "$142,500.00"], result: "Matched", figures: true },
          { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
          { row: "TX-4019 · DUPLICATE ENTRY", values: ["$88,320.50", "Not booked"], result: "Duplicate ID · BLOCKED", differs: true, figures: true },
          { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.25"], result: "Matched", figures: true },
          { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
        ],
        blockReason: "Duplicate wire ID TX-4019 detected ($88,320.50) — double-post hold."
      };
    }
    if (scenario === "unmatched_wire") {
      return {
        blocked: true,
        bankTotal: "$314,335.75",
        erpTotal: "$171,835.75",
        matchedCount: "3 of 4",
        varianceText: "$142,500.00",
        varianceCents: 14250000,
        causePer: 250,
        causeConfirmed: false,
        causes: [
          { value: 112000, label: "Unbooked outbound wire · review ($112,000)" },
          { value: 30500, label: "Cutoff timing hold · missing voucher ($30,500)" }
        ],
        rows: [
          { row: "TX-4018 · Unmatched Outbound Wire", values: ["$142,500.00", "$0.00"], result: "Unmatched · HOLD", differs: true, figures: true },
          { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
          { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.25"], result: "Matched", figures: true },
          { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
        ],
        blockReason: "Unmatched bank wire TX-4018 ($142,500.00) has no matching book entry."
      };
    }
    return {
      blocked: false,
      bankTotal: "$314,335.75",
      erpTotal: "$314,335.75",
      matchedCount: "4 of 4",
      varianceText: "$0.00",
      varianceCents: 0,
      causePer: 1,
      causeConfirmed: true,
      causes: [],
      rows: [
        { row: "TX-4018 · Payroll ACH", values: ["$142,500.00", "$142,500.00"], result: "Matched", figures: true },
        { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
        { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.25"], result: "Matched", figures: true },
        { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
      ],
      blockReason: `None — all 4 ${entity.period} entries matched down to the exact cent ($0.00).`
    };
  }, [scenario, entity.period]);

  const applyScenario = (next: FinScenario) => {
    setScenario(next);
    if (next === "clean") {
      onChangeBreach(
        false,
        `${entity.name}: Reconciled 4 ${entity.period} entries penny-exact ($0.00 variance).`,
        0,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411025\nTX-4021,1940500,1940500"
      );
    } else if (next === "penny_gap") {
      onChangeBreach(
        true,
        `${entity.name}: CLOSE BLOCKED — TX-4020 off by -$0.01 (bank vs book).`,
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411024\nTX-4021,1940500,1940500"
      );
    } else if (next === "duplicate_id") {
      onChangeBreach(
        true,
        `${entity.name}: CLOSE BLOCKED — Duplicate wire ID TX-4019 ($88,320.50).`,
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4019,8832050,0\nTX-4020,6411025,6411025"
      );
    } else {
      onChangeBreach(
        true,
        `${entity.name}: HOLD — Unmatched outbound bank wire TX-4018 ($142,500.00).`,
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,0\nTX-4019,8832050,8832050\nTX-4020,6411025,6411025\nTX-4021,1940500,1940500"
      );
    }
  };

  const exportWorkpaperCsv = () => {
    const header = "entity,period,transaction,bank_feed,erp_ledger,status";
    const lines = model.rows.map((r) => `"${entity.name}","${entity.period}","${r.row}","${r.values[0]}","${r.values[1]}","${r.result}"`);
    downloadText(`${entity.id}_cpa_tieout.csv`, [header, ...lines].join("\n"), "text/csv");
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. MULTI-ENTITY SWITCHER + CLOSE FLOW */}
      <Card title={`${entity.name} · Quarter-End Close (${entity.period})`} kicker="Live Close Pipeline · Switch company entity or inject a real accounting fault">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          {ENTITIES.map((e) => {
            const active = e.id === entityId;
            return (
              <button
                key={e.id}
                type="button"
                onClick={() => setEntityId(e.id)}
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
                {e.name} · {e.period}
              </button>
            );
          })}
        </div>

        <CloseFlow
          label={`${entity.name} close stages`}
          stages={[
            { name: "Bank & Book Feed", what: "Exact cent import", word: `${model.rows.length} rows loaded`, tone: "good" },
            {
              name: "Penny-Exact Tie-Out",
              what: "Zero-gap & duplicate check",
              word: model.blocked ? `Held (${model.varianceText})` : "Exact ($0.00)",
              tone: model.blocked ? "bad" : "good"
            },
            {
              name: "Controller & CPA Sign-Off",
              what: "Two different signers",
              word: stampsCount >= 2 ? "2 of 2 signed" : `${stampsCount} of 2 signed`,
              tone: stampsCount >= 2 ? "good" : "open"
            },
            {
              name: "Auditor Folder",
              what: "Locked SHA-256 PDF",
              word: model.blocked ? "BLOCKED" : stampsCount >= 2 ? "READY TO FILE" : "Waiting on signers",
              tone: model.blocked ? "bad" : stampsCount >= 2 ? "good" : "open"
            }
          ]}
        />
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
          <Button variant="primary" onClick={() => applyScenario("clean")}>
            Reconcile Clean ($0.00)
          </Button>
          <Button onClick={() => applyScenario("penny_gap")}>Inject $0.01 Gap</Button>
          <Button onClick={() => applyScenario("duplicate_id")}>Inject Duplicate Wire</Button>
          <Button onClick={() => applyScenario("unmatched_wire")}>Test Unmatched Wire</Button>
          <Button variant="secondary" onClick={exportWorkpaperCsv}>
            Download CPA Tie-Out CSV
          </Button>
        </div>
      </Card>

      {/* 2. BANK VS LEDGER TIE-OUT + CAUSE BAR */}
      <Card title="Bank Statement vs. Company Books Tie-Out" kicker={`${entity.bankRef} compared row by row against ${entity.erpRef}`}>
        <FigureRow
          figures={[
            { label: "Bank Cleared Feed", value: model.bankTotal },
            { label: "Company Books", value: model.erpTotal },
            { label: "Matched Rows", value: model.matchedCount },
            { label: "Net Difference", value: model.varianceText, hold: model.blocked }
          ]}
        />
        <div style={{ marginTop: 16 }}>
          <MatchTable
            caption="Side-by-side bank feed and company ledger comparison"
            docs={[
              { kind: "Bank Feed", ref: entity.bankRef },
              { kind: "Company Books", ref: entity.erpRef }
            ]}
            rows={model.rows}
          />
        </div>
        {model.blocked && model.causes.length > 0 && (
          <div style={{ marginTop: 18 }}>
            <CauseBar
              label={`Why the close stopped (${model.varianceText})`}
              causes={model.causes}
              per={model.causePer}
              confirmed={model.causeConfirmed}
            />
          </div>
        )}
      </Card>

      {/* 3. LIVE QUARTER CASH BRIDGE WATERFALL (EXACT SUM) */}
      <Card title={`${entity.name} · Quarter Cash Bridge ($ thousands)`} kicker="Opening cash + receipts − outflows = exact ending bank cash">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
          <StatusTag kind="public">EXACT BRIDGE · ${endingK.toLocaleString()}K ENDING CASH</StatusTag>
          <span style={{ fontSize: 12.5, color: "var(--sd-muted)" }}>Click any column to read the exact bank &amp; book line item.</span>
        </div>
        <Waterfall
          title={`${entity.name} (${entity.period}) cash movement from opening to ending cleared balance ($k)`}
          unit="$k"
          initialPick={1}
          pickPanel
          textToggle
          steps={[
            { label: "Opening bank cash", short: "Opening", change: entity.openingK, status: "public", note: `Verified prior-period closing balance for ${entity.name}.` },
            { label: "Customer receipts", short: "Receipts", change: entity.receiptsK, status: "public", note: "Cleared customer ACH and wire payments matched to invoices." },
            { label: "Payroll & taxes", short: "Payroll", change: entity.payrollK, status: "reading", note: "Bi-weekly payroll ACH batch tied to payroll register." },
            { label: "Cloud & suppliers", short: "Suppliers", change: entity.vendorsK, status: "reading", note: "Infrastructure and supplier settlements." },
            { label: "Facility lease", short: "Lease", change: entity.leaseK, status: "reading", note: "Monthly facility rent and utilities." }
          ]}
          total={{
            label: "Ending cleared cash",
            short: "Ending",
            value: endingK,
            status: "public",
            note: `Exact ending cash balance tied to ${entity.bankRef}.`
          }}
          checkNote={`All five cash movements add up exactly to $${endingK.toLocaleString()}k.`}
        />
      </Card>

      {/* 4. CLOSE AREA CONTROLS + SIGN-OFF LADDER */}
      <Card title="Four Close Desks" kicker="Sub-Ledger Status">
        <AreaControls
          label="Sub-ledger close areas"
          areas={[
            { area: "Cash & Bank", line: model.blocked ? model.blockReason : "All bank wires matched to the exact cent.", control: model.blocked ? "BLOCKED" : "READY" },
            { area: "Payroll & Tax", line: "Payroll register tied to books.", control: "READY" },
            { area: "Accounts Payable", line: "Supplier invoices matched to trial balance.", control: "READY" },
            { area: "Treasury / Other", line: "No complex holdings in this entity.", control: "NOT_IN_SCOPE" }
          ]}
        />
      </Card>

      <Card title="Two-Person Sign-Off Ladder" kicker="Each Step Requires a Different Named Person">
        <SignOffLadder
          label="Close approval ladder"
          steps={[
            { step: "Prepared", what: "Automatic penny-exact check", state: "done" },
            { step: "Reviewed", what: "Controller checks gaps & receipts", state: stampsCount >= 1 ? "done" : "now" },
            { step: "Ready", what: "CPA Auditor verifies seal & folder", state: stampsCount >= 2 ? "done" : stampsCount === 1 ? "now" : undefined },
            { step: "Signed Off", what: `${entity.period} packet locked for audit`, state: !model.blocked && stampsCount >= 2 ? "done" : undefined }
          ]}
        />
      </Card>

      {/* 5. CLOSE EVIDENCE PACKET */}
      <EvidencePacket
        title={`Close evidence packet · ${entity.packetCode}`}
        period={`${entity.name} · ${entity.period}`}
        closeStatus={model.blocked ? "BLOCKED" : "CLOSED"}
        checked="VERIFIED · SHA-256 chain intact"
        facts={[
          { label: "Difference", value: model.varianceText },
          { label: "Blocking reason", value: model.blockReason },
          { label: "Sign-offs", value: `${stampsCount} of 2 licensed specialists` }
        ]}
        counts={[
          { n: model.matchedCount, what: "rows matched" },
          { n: model.blocked ? "1" : "0", what: "active holds" },
          { n: "2", what: "source feeds" }
        ]}
        digest={latestSha}
        note="This packet records exact bank-to-book math and specialist stamps. It never posts entries into your accounting software."
      />
    </div>
  );
}
