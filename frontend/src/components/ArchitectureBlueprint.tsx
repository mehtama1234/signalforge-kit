import React, { useState } from "react";
import type { VerticalId } from "../data/startups";

interface Props {
  onSelect: (id: VerticalId) => void;
}

interface ProductNode {
  id: Exclude<VerticalId, "showcase">;
  x: number;
  title: string;
  plainRole: string;
  limit: string;
  icon: "arm" | "ledger" | "sensor" | "patch" | "shield";
}

const PRODUCTS: ProductNode[] = [
  { id: "robosafe", x: 32, title: "RoboSafe", plainRole: "Factory robots", limit: "150 N cap", icon: "arm" },
  { id: "finaudit", x: 196, title: "FinAudit", plainRole: "Company books", limit: "$0.00 gap", icon: "ledger" },
  { id: "iot", x: 360, title: "IoT QC", plainRole: "Room sensors", limit: "2% drift", icon: "sensor" },
  { id: "medreg", x: 524, title: "MedReg", plainRole: "Medical wearables", limit: "41.0 °C", icon: "patch" },
  { id: "biotrial", x: 688, title: "BioTrial", plainRole: "Clinical studies", limit: "0 names", icon: "shield" }
];

const CORE_BLOCKS = [
  { x: 42, w: 142, label: "Separate Accounts", sub: "Each company isolated" },
  { x: 196, w: 142, label: "Rule Checker", sub: "Same math every time" },
  { x: 350, w: 142, label: "Locked Logbook", sub: "Tamper-proof chain" },
  { x: 504, w: 142, label: "2-Person Sign-Off", sub: "Blocks self-approval" },
  { x: 658, w: 142, label: "PDF & CI Gate", sub: "Handout & auto-stop" }
];

function MiniGlyph({ icon, x, y, active }: { icon: ProductNode["icon"]; x: number; y: number; active: boolean }) {
  const stroke = active ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)";
  if (icon === "arm") {
    return (
      <g transform={`translate(${x},${y})`} stroke={stroke} strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round">
        <line x1="2" y1="20" x2="20" y2="20" />
        <path d="M7 20 L11 11 L19 7" />
        <circle cx="11" cy="11" r="2.2" fill="var(--sd-card, #fbf7f0)" />
        <circle cx="19" cy="7" r="2" fill={stroke} />
      </g>
    );
  }
  if (icon === "ledger") {
    return (
      <g transform={`translate(${x},${y})`} stroke={stroke} strokeWidth="1.7" fill="none">
        <rect x="2" y="3" width="18" height="17" rx="2" fill="var(--sd-card, #fbf7f0)" />
        <line x1="11" y1="3" x2="11" y2="20" />
        <line x1="2" y1="9" x2="20" y2="9" />
        <line x1="2" y1="14.5" x2="20" y2="14.5" />
      </g>
    );
  }
  if (icon === "sensor") {
    return (
      <g transform={`translate(${x},${y})`} stroke={stroke} strokeWidth="1.7" fill="none" strokeLinecap="round">
        <circle cx="11" cy="12" r="3" fill={stroke} />
        <path d="M6 16 A7 7 0 0 1 6 8" />
        <path d="M16 8 A7 7 0 0 1 16 16" />
        <path d="M3 19 A11 11 0 0 1 3 5" opacity="0.55" />
        <path d="M19 5 A11 11 0 0 1 19 19" opacity="0.55" />
      </g>
    );
  }
  if (icon === "patch") {
    return (
      <g transform={`translate(${x},${y})`} stroke={stroke} strokeWidth="1.7" fill="none">
        <rect x="2" y="5" width="18" height="13" rx="6.5" fill="var(--sd-card, #fbf7f0)" />
        <path d="M6 11.5 L9 11.5 L10.5 8 L12.5 15 L14 11.5 L16 11.5" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    );
  }
  return (
    <g transform={`translate(${x},${y})`} stroke={stroke} strokeWidth="1.7" fill="none" strokeLinejoin="round">
      <path d="M11 2 L19 5.5 V11.5 C19 16 15.5 19.2 11 21 C6.5 19.2 3 16 3 11.5 V5.5 Z" fill="var(--sd-card, #fbf7f0)" />
      <path d="M8 11.5 L10.2 13.7 L14.5 9.2" strokeLinecap="round" />
    </g>
  );
}

export function ArchitectureBlueprint({ onSelect }: Props) {
  const [hovered, setHovered] = useState<string | null>(null);

  return (
    <div>
      <svg
        viewBox="0 0 842 308"
        width="100%"
        role="img"
        aria-label="Clickable architecture diagram showing one shared zero-dependency core engine powering all five SignalForge products"
        style={{ display: "block", borderRadius: 4, border: "1px solid var(--sd-line, #d8cfc0)", background: "var(--sd-card, #fbf7f0)" }}
      >
        <defs>
          <pattern id="bp-grid" width="24" height="24" patternUnits="userSpaceOnUse">
            <path d="M 24 0 L 0 0 0 24" fill="none" stroke="var(--sd-line, #d8cfc0)" strokeWidth="0.6" opacity="0.45" />
          </pattern>
        </defs>

        <rect width="842" height="308" fill="url(#bp-grid)" />

        {/* TOP SECTION LABEL */}
        <text x="32" y="24" fontSize="10.5" fontWeight="700" letterSpacing="1" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
          TOP LAYER · FIVE READY-TO-RUN PRODUCTS (CLICK ANY BOX TO OPEN ITS WORKBENCH)
        </text>

        {/* RISER BUS LINES FROM SHARED CORE TO EACH PRODUCT */}
        <line x1="104" y1="146" x2="760" y2="146" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.6" strokeDasharray="4 4" opacity="0.55" />
        <line x1="421" y1="146" x2="421" y2="178" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2.4" />
        <polygon points="421,179 415,170 427,170" fill="var(--sd-rust, #9a4a22)" />

        {PRODUCTS.map((p) => {
          const isHover = hovered === p.id;
          const cx = p.x + 62;
          return (
            <g key={p.id}>
              {/* Vertical riser down to shared bus */}
              <line
                x1={cx}
                y1="120"
                x2={cx}
                y2="146"
                stroke={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
                strokeWidth={isHover ? 2.4 : 1.5}
              />
              <circle cx={cx} cy="146" r="3.5" fill={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />

              {/* Clickable Product Tile */}
              <g
                role="button"
                tabIndex={0}
                aria-label={`Open ${p.title} workspace for ${p.plainRole}`}
                style={{ cursor: "pointer" }}
                onClick={() => onSelect(p.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(p.id);
                  }
                }}
                onMouseEnter={() => setHovered(p.id)}
                onMouseLeave={() => setHovered(null)}
                onFocus={() => setHovered(p.id)}
                onBlur={() => setHovered(null)}
              >
                <rect
                  x={p.x}
                  y="38"
                  width="124"
                  height="82"
                  rx="4"
                  fill={isHover ? "var(--sd-sand, #ece4d5)" : "var(--sd-card, #fbf7f0)"}
                  stroke={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
                  strokeWidth={isHover ? 2.2 : 1.4}
                />
                <MiniGlyph icon={p.icon} x={p.x + 12} y={48} active={isHover} />
                <text x={p.x + 42} y="62" fontSize="13" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
                  {p.title}
                </text>
                <text x={p.x + 12} y="86" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {p.plainRole}
                </text>
                <rect
                  x={p.x + 12}
                  y="95"
                  width="100"
                  height="17"
                  rx="2"
                  fill={isHover ? "var(--sd-rust, #9a4a22)" : "var(--sd-sand, #ece4d5)"}
                />
                <text
                  x={p.x + 62}
                  y="107"
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="700"
                  fill={isHover ? "#fbf7f0" : "var(--sd-ink, #2b2622)"}
                  fontFamily="var(--sd-sans)"
                >
                  {isHover ? "Open desk →" : `Limit: ${p.limit}`}
                </text>
              </g>
            </g>
          );
        })}

        {/* SHARED CORE ENGINE CHASSIS */}
        <rect
          x="26"
          y="180"
          width="790"
          height="108"
          rx="5"
          fill="var(--sd-sand, #ece4d5)"
          stroke="var(--sd-ink, #2b2622)"
          strokeWidth="1.8"
        />
        <text x="42" y="201" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
          SHARED FOUNDATION · 46 MODULES (ONE CODEBASE)
        </text>
        <text x="800" y="201" textAnchor="end" fontSize="10.5" fontWeight="700" letterSpacing="0.6" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-sans)">
          RUNS OFFLINE OR IN CLOUD
        </text>

        {CORE_BLOCKS.map((b) => (
          <g key={b.label}>
            <rect
              x={b.x}
              y="214"
              width={b.w}
              height="58"
              rx="3"
              fill="var(--sd-card, #fbf7f0)"
              stroke="var(--sd-line, #d8cfc0)"
              strokeWidth="1.2"
            />
            <text x={b.x + 10} y="237" fontSize="11.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
              {b.label}
            </text>
            <text x={b.x + 10} y="255" fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              {b.sub}
            </text>
          </g>
        ))}
      </svg>

      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginTop: 10, fontSize: 12.5, color: "var(--sd-muted)" }}>
        <span>Built once, reused five times: every bug fix or security upgrade protects all five products at once.</span>
        <span>Tip: Click any product box above to jump right into its interactive test bench.</span>
      </div>
    </div>
  );
}
