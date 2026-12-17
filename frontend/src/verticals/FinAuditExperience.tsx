import React, { useMemo, useState } from "react";
import { Button, Card } from "@mehtama1234/signal-desk-ui";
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

export function FinAuditExperience({ hasGap, latestSha, stampsCount, onChangeBreach }: FinAuditProps) {
  const [scenario, setScenario] = useState<FinScenario>(hasGap ? "penny_gap" : "clean");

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
        causes: [{ value: 1, label: "ERP float rounding on TX-4020 (1 cent)" }],
        rows: [
          { row: "TX-4018 · Payroll ACH", values: ["$142,500.00", "$142,500.00"], result: "Matched", figures: true },
          { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
          { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.24"], result: "Differs by -$0.01 · HELD", differs: true, figures: true },
          { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
        ],
        blockReason: "TX-4020 integer-cent variance (-$0.01) exceeds $0.00 SOX close policy."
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
        blockReason: "Duplicate entry ID TX-4019 detected ($88,320.50) — AML & SOX double-post hold."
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
          { value: 112000, label: "Unbooked outbound wire · AML review ($112,000)" },
          { value: 30500, label: "Cutoff timing hold · pending voucher ($30,500)" }
        ],
        rows: [
          { row: "TX-4018 · Unmatched Outbound Wire", values: ["$142,500.00", "$0.00"], result: "Unmatched · AML HOLD", differs: true, figures: true },
          { row: "TX-4019 · Cloud Infra Wire", values: ["$88,320.50", "$88,320.50"], result: "Matched", figures: true },
          { row: "TX-4020 · Supplier FX Settlement", values: ["$64,110.25", "$64,110.25"], result: "Matched", figures: true },
          { row: "TX-4021 · Facility Lease", values: ["$19,405.00", "$19,405.00"], result: "Matched", figures: true }
        ],
        blockReason: "Unmatched high-value bank wire TX-4018 ($142,500.00) missing ERP voucher."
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
      blockReason: "None — all 4 Q4 close entries reconciled penny-exact ($0.00 variance)."
    };
  }, [scenario]);

  const applyScenario = (next: FinScenario) => {
    setScenario(next);
    if (next === "clean") {
      onChangeBreach(
        false,
        "Reconciled 4 Q4 close entries penny-exact ($0.00 variance, 0 duplicate IDs).",
        0,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411025\nTX-4021,1940500,1940500"
      );
    } else if (next === "penny_gap") {
      onChangeBreach(
        true,
        "CLOSE BLOCKED: TX-4020 variance -$0.01 (bank 6411025c vs ERP 6411024c).",
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4020,6411025,6411024\nTX-4021,1940500,1940500"
      );
    } else if (next === "duplicate_id") {
      onChangeBreach(
        true,
        "CLOSE BLOCKED: Duplicate wire ID TX-4019 detected ($88,320.50 double-post).",
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,14250000\nTX-4019,8832050,8832050\nTX-4019,8832050,0\nTX-4020,6411025,6411025"
      );
    } else {
      onChangeBreach(
        true,
        "AML HOLD: Unmatched outbound bank wire TX-4018 ($142,500.00) has no ERP journal entry.",
        1,
        "entry_id,bank_cents,erp_cents\nTX-4018,14250000,0\nTX-4019,8832050,8832050\nTX-4020,6411025,6411025\nTX-4021,1940500,1940500"
      );
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. CLOSE FLOW & SCENARIO TRIGGERS */}
      <Card title="SOX 404 Quarter-End Close Pipeline · FY2026 Q4" kicker="Live Close State Machine">
        <CloseFlow
          label="Q4 quarter-end close stages"
          stages={[
            { name: "Bank & ERP Feed", what: "Integer-cent import", word: "4 rows loaded", tone: "good" },
            {
              name: "Penny-Exact Tie-Out",
              what: "Zero-variance & duplicate check",
              word: model.blocked ? `Held (${model.varianceText})` : "Penny-exact ($0.00)",
              tone: model.blocked ? "bad" : "good"
            },
            {
              name: "Controller & CPA Sign-Off",
              what: "Four-eyes dual control",
              word: stampsCount >= 2 ? "2 of 2 signed" : `${stampsCount} of 2 signed`,
              tone: stampsCount >= 2 ? "good" : "open"
            },
            {
              name: "Auditor Evidence Packet",
              what: "SHA-256 sealed workpaper",
              word: model.blocked ? "BLOCKED" : stampsCount >= 2 ? "READY TO FILE" : "Waiting on signers",
              tone: model.blocked ? "bad" : stampsCount >= 2 ? "good" : "open"
            }
          ]}
        />
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
          <Button variant="primary" onClick={() => applyScenario("clean")}>
            Reconcile Clean ($0.00)
          </Button>
          <Button onClick={() => applyScenario("penny_gap")}>Inject $0.01 Discrepancy</Button>
          <Button onClick={() => applyScenario("duplicate_id")}>Inject Duplicate Wire ID</Button>
          <Button onClick={() => applyScenario("unmatched_wire")}>Test AML Unmatched Wire</Button>
        </div>
      </Card>

      {/* 2. FIGURE ROW + SIDE-BY-SIDE MATCH TABLE */}
      <Card title="Bank Statement vs. ERP General Ledger Tie-Out" kicker="Exact Integer-Cent Reconciliation">
        <FigureRow
          figures={[
            { label: "Bank Cleared Feed", value: model.bankTotal },
            { label: "ERP Booked Ledger", value: model.erpTotal },
            { label: "Matched Entries", value: model.matchedCount },
            { label: "Net Variance", value: model.varianceText, hold: model.blocked }
          ]}
        />
        <div style={{ marginTop: 16 }}>
          <MatchTable
            caption="Side-by-side bank feed and ERP general ledger comparison"
            docs={[
              { kind: "Bank Feed", ref: "SVB-Q4-STMT" },
              { kind: "ERP Ledger", ref: "NETSUITE-GL-400" }
            ]}
            rows={model.rows}
          />
        </div>
        {model.blocked && model.causes.length > 0 && (
          <div style={{ marginTop: 18 }}>
            <CauseBar
              label={`Variance cause breakdown (${model.varianceText})`}
              causes={model.causes}
              per={model.causePer}
              confirmed={model.causeConfirmed}
            />
          </div>
        )}
      </Card>

      {/* 3. CLOSE AREA CONTROLS + SIGN-OFF LADDER (FULL-WIDTH 4-ACROSS) */}
      <Card title="Close Area Controls" kicker="Sub-Ledger Gate Status">
        <AreaControls
          label="Sub-ledger close areas"
          areas={[
            { area: "Cash & Bank", line: model.blocked ? model.blockReason : "All 4 bank wires matched penny-exact.", control: model.blocked ? "BLOCKED" : "READY" },
            { area: "Payroll & Tax", line: "ADP payroll register tied to GL-6100.", control: "READY" },
            { area: "Accounts Payable", line: "Vendor aging reconciled to trial balance.", control: "READY" },
            { area: "Crypto / Treasury", line: "No digital asset holdings in Q4 entity.", control: "NOT_IN_SCOPE" }
          ]}
        />
      </Card>

      <Card title="Four-Eyes Sign-Off Ladder" kicker="Each Step Requires a Different Hand">
        <SignOffLadder
          label="SOX 404 approval ladder"
          steps={[
            { step: "Prepared", what: "Automated integer-cent tie-out engine", state: "done" },
            { step: "Reviewed", what: "Controller checks variance & vouchers", state: stampsCount >= 1 ? "done" : "now" },
            { step: "Ready", what: "CPA Auditor verifies hash & workpaper", state: stampsCount >= 2 ? "done" : stampsCount === 1 ? "now" : undefined },
            { step: "Signed Off", what: "Q4 Close Packet locked for external audit", state: !model.blocked && stampsCount >= 2 ? "done" : undefined }
          ]}
        />
      </Card>

      {/* 4. CLOSE EVIDENCE PACKET */}
      <EvidencePacket
        title="Close evidence packet · CLOSE-Q4-2026"
        period="FY2026 Q4 (Oct 1 – Dec 31)"
        closeStatus={model.blocked ? "BLOCKED" : "CLOSED"}
        checked="VERIFIED · SHA-256 chain intact"
        facts={[
          { label: "Variance", value: model.varianceText },
          { label: "Blocking reason", value: model.blockReason },
          { label: "Sign-offs", value: `${stampsCount} of 2 licensed specialists` }
        ]}
        counts={[
          { n: model.matchedCount, what: "rows matched" },
          { n: model.blocked ? "1" : "0", what: "active holds" },
          { n: "2", what: "source feeds" }
        ]}
        digest={latestSha}
        note="This packet records deterministic bank-to-ERP math and specialist stamps. It has no financial posting authority and writes nothing to your ERP."
      />
    </div>
  );
}
