import React, { useMemo, useState } from "react";
import { StatStrip, StatusTag } from "@mehtama1234/signal-desk-ui";

interface Preset {
  id: string;
  label: string;
  batchNoun: string;
  manualHrs: number;
  sfHrs: number;
  defaultBatches: number;
  defaultRate: number;
}

const PRESETS: Preset[] = [
  { id: "robosafe", label: "RoboSafe · Robot updates", batchNoun: "firmware releases", manualHrs: 72, sfHrs: 4, defaultBatches: 2, defaultRate: 135 },
  { id: "finaudit", label: "FinAudit · Company books", batchNoun: "close cycles", manualHrs: 240, sfHrs: 18, defaultBatches: 1, defaultRate: 120 },
  { id: "iot", label: "IoT QC · Room sensors", batchNoun: "weekly checks", manualHrs: 8, sfHrs: 0.5, defaultBatches: 12, defaultRate: 85 },
  { id: "medreg", label: "MedReg · Medical devices", batchNoun: "lab test folders", manualHrs: 160, sfHrs: 15, defaultBatches: 1, defaultRate: 155 },
  { id: "biotrial", label: "BioTrial · Clinical studies", batchNoun: "site exports", manualHrs: 56, sfHrs: 4, defaultBatches: 3, defaultRate: 125 }
];

export function PilotSavingsCalculator() {
  const [presetId, setPresetId] = useState<string>("robosafe");
  const [batchesPerMonth, setBatchesPerMonth] = useState<number>(2);
  const [hourlyRate, setHourlyRate] = useState<number>(135);

  const preset = useMemo(() => PRESETS.find((p) => p.id === presetId) || PRESETS[0], [presetId]);

  const selectPreset = (p: Preset) => {
    setPresetId(p.id);
    setBatchesPerMonth(p.defaultBatches);
    setHourlyRate(p.defaultRate);
  };

  const manualMonthly = preset.manualHrs * batchesPerMonth;
  const sfMonthly = preset.sfHrs * batchesPerMonth;
  const savedMonthly = Math.max(0, manualMonthly - sfMonthly);
  const savedYearlyHrs = Math.round(savedMonthly * 12);
  const savedYearlyUsd = Math.round(savedYearlyHrs * hourlyRate);
  const workWeeksSaved = (savedYearlyHrs / 40).toFixed(1);
  const pctCut = manualMonthly > 0 ? Math.round((savedMonthly / manualMonthly) * 100) : 0;

  // Honest single-scale bar widths (max bar = 520px inside 760px SVG)
  const barMax = 500;
  const manualW = barMax;
  const sfW = Math.max(10, Math.round((sfMonthly / Math.max(1, manualMonthly)) * barMax));

  return (
    <div>
      {/* Product Preset Selector */}
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
        {PRESETS.map((p) => {
          const active = p.id === presetId;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => selectPreset(p)}
              aria-pressed={active}
              style={{
                padding: "7px 12px",
                borderRadius: 99,
                border: active ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                background: active ? "var(--sd-ink, #2b2622)" : "var(--sd-card, #fbf7f0)",
                color: active ? "var(--sd-paper, #f3ede2)" : "var(--sd-ink, #2b2622)",
                fontSize: 12.5,
                fontWeight: 600,
                cursor: "pointer",
                fontFamily: "var(--sd-sans)"
              }}
            >
              {p.label}
            </button>
          );
        })}
      </div>

      {/* Sliders */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
          gap: 16,
          padding: "14px 16px",
          borderRadius: 4,
          background: "var(--sd-sand, #ece4d5)",
          color: "var(--sd-ink, #2b2622)",
          border: "1px solid var(--sd-line, #d8cfc0)",
          marginBottom: 16
        }}
      >
        <label style={{ display: "block" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
            <span>How many {preset.batchNoun} per month?</span>
            <span style={{ color: "var(--sd-rust, #9a4a22)", fontFamily: "var(--sd-mono)" }}>{batchesPerMonth} / mo</span>
          </div>
          <input
            type="range"
            min={1}
            max={20}
            step={1}
            value={batchesPerMonth}
            onChange={(e) => setBatchesPerMonth(Number(e.target.value))}
            aria-label={`Number of ${preset.batchNoun} per month`}
            style={{ width: "100%", accentColor: "var(--sd-rust, #9a4a22)" }}
          />
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--sd-muted, #5a5047)" }}>
            <span>1 / mo</span>
            <span>10 / mo</span>
            <span>20 / mo</span>
          </div>
        </label>

        <label style={{ display: "block" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
            <span>Average team hourly cost</span>
            <span style={{ color: "var(--sd-rust, #9a4a22)", fontFamily: "var(--sd-mono)" }}>${hourlyRate} / hr</span>
          </div>
          <input
            type="range"
            min={60}
            max={250}
            step={5}
            value={hourlyRate}
            onChange={(e) => setHourlyRate(Number(e.target.value))}
            aria-label="Average team hourly cost in US dollars"
            style={{ width: "100%", accentColor: "var(--sd-rust, #9a4a22)" }}
          />
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--sd-muted, #5a5047)" }}>
            <span>$60 / hr</span>
            <span>$155 / hr</span>
            <span>$250 / hr</span>
          </div>
        </label>
      </div>

      {/* Key Figures Strip */}
      <div style={{ marginBottom: 16 }}>
        <StatStrip
          items={[
            { label: "Hours freed each year", value: `${savedYearlyHrs.toLocaleString()} hrs` },
            { label: "Work-weeks given back", value: `${workWeeksSaved} wks` },
            { label: "Estimated yearly savings", value: `$${savedYearlyUsd.toLocaleString()}` },
            { label: "Manual work removed", value: `${pctCut}%` }
          ]}
        />
      </div>

      {/* Honest Single-Scale Monthly Bar Visual */}
      <svg
        viewBox="0 0 780 156"
        width="100%"
        role="img"
        aria-label={`Monthly team hours comparison: ${manualMonthly} hours with manual spreadsheets versus ${sfMonthly} hours with SignalForge`}
        style={{
          display: "block",
          borderRadius: 4,
          border: "1px solid var(--sd-line, #d8cfc0)",
          background: "var(--sd-card, #fbf7f0)"
        }}
      >
        <text x="18" y="24" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
          MONTHLY TEAM HOURS ON ONE HONEST SCALE ({batchesPerMonth} {preset.batchNoun.toUpperCase()} / MONTH)
        </text>

        {/* Row 1: Manual Spreadsheets */}
        <text x="18" y="59" fontSize="12.5" fontWeight="600" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
          Manual spreadsheets
        </text>
        <rect x="172" y="42" width={manualW} height="24" rx="3" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.2" />
        <text x={172 + manualW + 10} y="59" fontSize="12.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
          {manualMonthly.toFixed(0)} hrs
        </text>

        {/* Row 2: SignalForge + Saved Gap Bracket */}
        <text x="18" y="103" fontSize="12.5" fontWeight="600" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
          With SignalForge
        </text>
        <rect x="172" y="86" width={sfW} height="24" rx="3" fill="var(--sd-ink, #2b2622)" />
        {/* Dashed Saved Region */}
        <rect
          x={172 + sfW + 4}
          y="86"
          width={Math.max(0, manualW - sfW - 4)}
          height="24"
          rx="3"
          fill="none"
          stroke="var(--sd-rust, #9a4a22)"
          strokeWidth="1.4"
          strokeDasharray="5 4"
        />
        {manualW - sfW > 130 && (
          <text
            x={172 + sfW + (manualW - sfW) / 2}
            y="102"
            textAnchor="middle"
            fontSize="11.5"
            fontWeight="700"
            fill="var(--sd-rust, #9a4a22)"
            fontFamily="var(--sd-sans)"
          >
            {savedMonthly.toFixed(1)} hrs saved every month
          </text>
        )}
        <text x={172 + manualW + 10} y="103" fontSize="12.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
          {sfMonthly.toFixed(1)} hrs
        </text>

        {/* Baseline note */}
        <line x1="18" y1="128" x2="762" y2="128" stroke="var(--sd-line, #d8cfc0)" strokeWidth="1" />
        <text x="18" y="145" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
          Each batch drops from {preset.manualHrs} hrs to {preset.sfHrs} hrs · Solid ink = computer + human review · Dashed rust = hours freed
        </text>
      </svg>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginTop: 10 }}>
        <StatusTag kind="illustrative">Planning estimate from your sliders</StatusTag>
        <span style={{ fontSize: 12, color: "var(--sd-muted, #5a5047)" }}>
          Every site is different — test with one real file in Week 1 to measure your own exact speedup.
        </span>
      </div>
    </div>
  );
}
