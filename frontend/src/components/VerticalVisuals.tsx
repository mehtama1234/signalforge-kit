import React from "react";

export function RoboSafeCutaway({ torque, speed, maxTorque = 150 }: { torque: number; speed: number; maxTorque?: number }) {
  const breach = torque > maxTorque || speed > 250;
  const wallX = Math.max(220, Math.min(390, 120 + (maxTorque / 210) * 300));
  const armX = Math.min(448, 120 + (torque / 210) * 300);
  const strokeMain = breach ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)";
  return (
    <svg viewBox="0 0 480 150" width="100%" role="img" aria-label="Scaled robot cell force wall cutaway schematic" style={{ display: "block", marginBottom: 12 }}>
      <rect x="2" y="2" width="476" height="146" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
      <rect x={wallX} y="14" width={464 - wallX} height="122" fill={breach ? "rgba(154, 74, 34, 0.14)" : "var(--sd-sand, #ece4d5)"} />
      <line x1={wallX} y1="14" x2={wallX} y2="136" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2" strokeDasharray="5 4" />
      <text x={wallX - 6} y="28" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
        {maxTorque} N STOP WALL
      </text>
      <rect x="26" y="106" width="56" height="22" rx="3" fill="var(--sd-ink, #2b2622)" />
      <line x1="54" y1="106" x2="128" y2="54" stroke={strokeMain} strokeWidth="6" strokeLinecap="round" />
      <line x1="128" y1="54" x2={armX} y2="74" stroke={strokeMain} strokeWidth="5" strokeLinecap="round" />
      <circle cx="54" cy="106" r="6" fill="var(--sd-card, #fbf7f0)" stroke={strokeMain} strokeWidth="2.2" />
      <circle cx="128" cy="54" r="6" fill="var(--sd-card, #fbf7f0)" stroke={strokeMain} strokeWidth="2.2" />
      <circle cx={armX} cy="74" r="7" fill={strokeMain} />
      <text x="18" y="140" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fill={breach ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"}>
        J2 Peak: {torque} N · TCP: {speed} mm/s · {breach ? "E-STOP LATCHED" : "SAFE CELL ENVELOPE"}
      </text>
    </svg>
  );
}

export function IotDriftBandSvg({ quarantined }: { quarantined: boolean }) {
  const nodes = [
    { id: "N1", x: 64, t: 22.4, drift: false },
    { id: "N2", x: 140, t: 27.2, drift: true },
    { id: "N3", x: 216, t: 22.1, drift: false },
    { id: "N4", x: 292, t: 22.3, drift: false },
    { id: "N5", x: 368, t: 21.9, drift: false },
    { id: "N6", x: 432, t: 22.5, drift: false }
  ];
  const yOf = (temp: number) => Math.max(18, Math.min(120, 128 - (temp - 18) * 9.5));
  return (
    <svg viewBox="0 0 480 144" width="100%" role="img" aria-label="Edge sensor fleet temperature drift band chart" style={{ display: "block", marginBottom: 14 }}>
      <rect x="2" y="2" width="476" height="140" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
      <rect x="22" y={yOf(24.7)} width="436" height={yOf(19.7) - yOf(24.7)} fill="var(--sd-sand, #ece4d5)" />
      <line x1="22" y1={yOf(24.7)} x2="458" y2={yOf(24.7)} stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.3" strokeDasharray="4 4" />
      <line x1="22" y1={yOf(19.7)} x2="458" y2={yOf(19.7)} stroke="var(--sd-muted, #7d7268)" strokeWidth="1.1" strokeDasharray="4 4" />
      <text x="454" y={yOf(24.7) - 5} textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill="var(--sd-rust, #9a4a22)">
        UPPER BAND 24.7 °C
      </text>
      {nodes.map((n) => {
        const cy = yOf(n.t);
        const fill = n.drift ? (quarantined ? "var(--sd-card, #fbf7f0)" : "var(--sd-rust, #9a4a22)") : "var(--sd-ink, #2b2622)";
        const stroke = n.drift ? (quarantined ? "var(--sd-muted, #7d7268)" : "var(--sd-rust, #9a4a22)") : "var(--sd-ink, #2b2622)";
        return (
          <g key={n.id}>
            <circle cx={n.x} cy={cy} r="7" fill={fill} stroke={stroke} strokeWidth="2" strokeDasharray={n.drift && quarantined ? "2 2" : undefined} />
            <text x={n.x} y={cy + 20} textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill="var(--sd-muted, #5a5047)">
              {n.id}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function MedRegOscilloscopeSvg({ thermal, maxThermal = 41.0 }: { thermal: number; maxThermal?: number }) {
  const fault = thermal >= maxThermal;
  const pts = fault
    ? "18,96 78,92 138,84 198,72 248,22 308,58 368,78 428,82 462,80"
    : "18,96 78,92 138,88 198,82 248,74 308,80 368,84 428,86 462,84";
  return (
    <svg viewBox="0 0 480 132" width="100%" role="img" aria-label="IEC 60601 bench thermal oscilloscope trace" style={{ display: "block", marginBottom: 12 }}>
      <rect x="2" y="2" width="476" height="128" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
      <line x1="18" y1="42" x2="462" y2="42" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.5" strokeDasharray="5 4" />
      <text x="458" y="34" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
        {maxThermal.toFixed(1)} °C IEC 60601 CUTOFF
      </text>
      <polyline points={pts} fill="none" stroke={fault ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth="2.5" />
      <circle cx="248" cy={fault ? 22 : 74} r="5" fill={fault ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />
      <text x="18" y="118" fontFamily="IBM Plex Mono, monospace" fontSize="10.5" fill={fault ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"}>
        REQ-002 Peak: {thermal.toFixed(1)} °C · Leakage 2.1 µA · {fault ? "510(k) BINDER LOCKED" : "ALL 4 SAFETY GATES PASSED"}
      </text>
    </svg>
  );
}

export function BioTrialPipelineSvg({ blocked }: { blocked: boolean }) {
  return (
    <svg viewBox="0 0 480 118" width="100%" role="img" aria-label="On-device zero-PHI scrubbing pipeline diagram" style={{ display: "block", marginBottom: 12 }}>
      <rect x="2" y="2" width="476" height="114" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
      <rect x="16" y="28" width="124" height="58" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.3" />
      <text x="78" y="52" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="12" fontWeight="600" fill="var(--sd-ink, #2b2622)">
        1. Browser Laptop
      </text>
      <text x="78" y="70" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill="var(--sd-muted, #5a5047)">
        Strip Name &amp; DOB
      </text>
      <line x1="140" y1="57" x2="176" y2="57" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.6" />
      <rect x="176" y="28" width="128" height="58" rx="4" fill={blocked ? "rgba(154, 74, 34, 0.14)" : "var(--sd-card, #fbf7f0)"} stroke={blocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth={blocked ? "2.4" : "1.3"} />
      <text x="240" y="52" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="12" fontWeight="600" fill={blocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}>
        2. Zero-PHI Guard
      </text>
      <text x="240" y="70" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill={blocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"}>
        {blocked ? "BLOCKED RAW PHI" : "0 PHI BYTES SEEN"}
      </text>
      <line x1="304" y1="57" x2="340" y2="57" stroke={blocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth="1.6" strokeDasharray={blocked ? "3 3" : undefined} />
      <rect x="340" y="28" width="124" height="58" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.3" strokeDasharray={blocked ? "4 3" : undefined} />
      <text x="402" y="52" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="12" fontWeight="600" fill="var(--sd-ink, #2b2622)">
        3. Part 11 Vault
      </text>
      <text x="402" y="70" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill="var(--sd-muted, #5a5047)">
        {blocked ? "WRITE HELD" : "SHA-256 SEALED"}
      </text>
    </svg>
  );
}
