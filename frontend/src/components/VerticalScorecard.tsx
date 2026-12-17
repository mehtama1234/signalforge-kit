import React, { useState } from "react";
import type { VerticalId } from "../data/startups";

interface Props {
  onSelect: (id: VerticalId) => void;
}

interface Row {
  id: Exclude<VerticalId, "showcase">;
  name: string;
  team: string;
  stopsWhat: string;
  hoursCutPct: number;
  checkSpeed: string;
  offlineReady: number; // 1-5
}

const ROWS: Row[] = [
  { id: "robosafe", name: "RoboSafe", team: "Factory robot teams", stopsWhat: "Unsafe wrist hit (>150 N)", hoursCutPct: 94, checkSpeed: "0.03 s", offlineReady: 5 },
  { id: "finaudit", name: "FinAudit", team: "Accounting & close teams", stopsWhat: "1-cent bank/book gap", hoursCutPct: 93, checkSpeed: "0.04 s", offlineReady: 4 },
  { id: "iot", name: "IoT QC", team: "Cold-room & site ops", stopsWhat: "Drifting sensor readings", hoursCutPct: 97, checkSpeed: "0.02 s", offlineReady: 5 },
  { id: "medreg", name: "MedReg", team: "Wearable device labs", stopsWhat: "Overheating patch (>41 °C)", hoursCutPct: 91, checkSpeed: "0.03 s", offlineReady: 5 },
  { id: "biotrial", name: "BioTrial", team: "Clinical study coordinators", stopsWhat: "Leaked patient names", hoursCutPct: 93, checkSpeed: "0.01 s", offlineReady: 5 }
];

export function VerticalScorecard({ onSelect }: Props) {
  const [hovered, setHovered] = useState<string | null>(null);

  return (
    <div>
      <div style={{ overflowX: "auto" }}>
        <svg
          viewBox="0 0 840 278"
          width="100%"
          style={{
            minWidth: 660,
            display: "block",
            borderRadius: 4,
            border: "1px solid var(--sd-line, #d8cfc0)",
            background: "var(--sd-card, #fbf7f0)"
          }}
          role="img"
          aria-label="Side-by-side comparison of all five SignalForge products showing what each stops, manual hours cut, check speed, and offline readiness"
        >
          {/* Header Row */}
          <rect x="0" y="0" width="840" height="36" fill="var(--sd-sand, #ece4d5)" />
          <line x1="0" y1="36" x2="840" y2="36" stroke="var(--sd-line, #d8cfc0)" strokeWidth="1.2" />

          <text x="18" y="22" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            PRODUCT &amp; TEAM
          </text>
          <text x="208" y="22" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            BIGGEST MISTAKE STOPPED
          </text>
          <text x="430" y="22" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            MANUAL HOURS CUT
          </text>
          <text x="615" y="22" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            CHECK TIME
          </text>
          <text x="708" y="22" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            OFFLINE READY
          </text>

          {ROWS.map((r, idx) => {
            const y = 36 + idx * 48;
            const isHover = hovered === r.id;
            const barW = Math.round((r.hoursCutPct / 100) * 116);

            return (
              <g
                key={r.id}
                role="button"
                tabIndex={0}
                aria-label={`Open ${r.name} workspace`}
                style={{ cursor: "pointer" }}
                onClick={() => onSelect(r.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(r.id);
                  }
                }}
                onMouseEnter={() => setHovered(r.id)}
                onMouseLeave={() => setHovered(null)}
                onFocus={() => setHovered(r.id)}
                onBlur={() => setHovered(null)}
              >
                <rect
                  x="0"
                  y={y}
                  width="840"
                  height="48"
                  fill={isHover ? "var(--sd-sand, #ece4d5)" : "transparent"}
                />
                {idx > 0 && <line x1="16" y1={y} x2="824" y2={y} stroke="var(--sd-line, #d8cfc0)" strokeWidth="0.9" />}

                {/* Left accent bar on hover */}
                {isHover && <rect x="0" y={y} width="4" height="48" fill="var(--sd-rust, #9a4a22)" />}

                {/* Product & Team */}
                <text x="18" y={y + 21} fontSize="13.5" fontWeight="700" fill={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-serif)">
                  {r.name}
                </text>
                <text x="18" y={y + 37} fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {r.team}
                </text>

                {/* Biggest Mistake Stopped */}
                <text x="208" y={y + 28} fontSize="12" fontWeight="600" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
                  {r.stopsWhat}
                </text>

                {/* Manual Hours Cut Scale Bar */}
                <rect x="430" y={y + 18} width="116" height="12" rx="2" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-line, #d8cfc0)" strokeWidth="0.8" />
                <rect x="430" y={y + 18} width={barW} height="12" rx="2" fill={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />
                <text x="554" y={y + 28} fontSize="12" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
                  {r.hoursCutPct}%
                </text>

                {/* Check Speed */}
                <text x="615" y={y + 28} fontSize="12" fontWeight="600" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
                  {r.checkSpeed}
                </text>

                {/* Offline Readiness 5-Dot Meter */}
                {[1, 2, 3, 4, 5].map((dot) => (
                  <circle
                    key={dot}
                    cx={708 + (dot - 1) * 16}
                    cy={y + 24}
                    r="4.5"
                    fill={dot <= r.offlineReady ? (isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)") : "none"}
                    stroke="var(--sd-ink, #2b2622)"
                    strokeWidth="1.2"
                  />
                ))}

                {/* Jump Cue */}
                <text x="822" y={y + 28} textAnchor="end" fontSize="11.5" fontWeight="700" fill={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"} fontFamily="var(--sd-sans)">
                  →
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginTop: 10, fontSize: 12.5, color: "var(--sd-muted, #5a5047)" }}>
        <span>Click any row above to jump directly into that product's live workbench.</span>
        <span>Filled dots = works completely offline without external cloud packages.</span>
      </div>
    </div>
  );
}
