import React from "react";

interface Props {
  startupName: string;
  runId: string;
  sha256: string;
  roles: [string, string];
  stamps: [string, string];
  blocked: boolean;
  summary: string;
}

export function CertificatePreview({ startupName, runId, sha256, roles, stamps, blocked, summary }: Props) {
  const signedCount = stamps.filter(Boolean).length;
  const ready = !blocked && signedCount === 2;

  const statusText = blocked
    ? "LOCKED · RULE BREACH ACTIVE"
    : ready
      ? "READY TO PRINT · TWO-PERSON SIGNED"
      : `WAITING · ${signedCount} OF 2 STAMPS`;

  return (
    <div style={{ marginTop: 14 }}>
      <svg
        viewBox="0 0 540 226"
        width="100%"
        role="img"
        aria-label={`Live certificate preview for ${startupName}: ${statusText}`}
        style={{
          display: "block",
          borderRadius: 4,
          border: blocked ? "2px double var(--sd-rust, #9a4a22)" : "1.4px solid var(--sd-ink, #2b2622)",
          background: "var(--sd-card, #fbf7f0)"
        }}
      >
        {/* Outer Archival Frame */}
        <rect
          x="8"
          y="8"
          width="524"
          height="210"
          rx="2"
          fill="none"
          stroke={blocked ? "var(--sd-rust, #9a4a22)" : "var(--sd-line, #d8cfc0)"}
          strokeWidth="1"
          strokeDasharray={blocked ? "5 3" : undefined}
        />

        {/* Header */}
        <text x="22" y="30" fontSize="9.5" fontWeight="700" letterSpacing="1.2" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
          LIVE PDF HANDOUT PREVIEW · UPDATES AS YOU STAMP
        </text>
        <text x="518" y="30" textAnchor="end" fontSize="9.5" fontWeight="700" fill={blocked || !ready ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-sans)">
          {statusText}
        </text>
        <line x1="22" y1="38" x2="518" y2="38" stroke="var(--sd-line, #d8cfc0)" strokeWidth="1" />

        {/* Title & Summary */}
        <text x="22" y="60" fontSize="15.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
          {startupName} — Release Certificate
        </text>
        <text x="22" y="78" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
          {summary.slice(0, 74)}
          {summary.length > 74 ? "…" : ""}
        </text>

        {/* Seal Strip */}
        <rect x="22" y="90" width="496" height="28" rx="3" fill="var(--sd-sand, #ece4d5)" />
        <text x="32" y="108" fontSize="10" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
          RUN: {runId}
        </text>
        <text x="508" y="108" textAnchor="end" fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
          SHA-256: {sha256.slice(0, 16)}…{sha256.slice(-8)}
        </text>

        {/* Two Specialist Signature Boxes */}
        {[0, 1].map((idx) => {
          const x = idx === 0 ? 22 : 278;
          const who = stamps[idx];
          return (
            <g key={roles[idx]}>
              <rect
                x={x}
                y="130"
                width="240"
                height="72"
                rx="3"
                fill="var(--sd-card, #fbf7f0)"
                stroke={who ? "var(--sd-ink, #2b2622)" : "var(--sd-line, #d8cfc0)"}
                strokeWidth={who ? 1.5 : 1.1}
                strokeDasharray={who ? undefined : "4 3"}
              />
              <text x={x + 12} y="149" fontSize="9.5" fontWeight="700" letterSpacing="0.6" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                SIGNER {idx + 1} · {roles[idx].toUpperCase()}
              </text>
              {who ? (
                <>
                  <text x={x + 12} y="172" fontSize="13" fontWeight="700" fontStyle="italic" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
                    {who}
                  </text>
                  <text x={x + 12} y="190" fontSize="9.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
                    ✓ STAMPED &amp; VERIFIED
                  </text>
                </>
              ) : (
                <text x={x + 12} y="174" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  Waiting for named specialist stamp…
                </text>
              )}
            </g>
          );
        })}

        {/* Diagonal Blocked Stamp if Rule Breached */}
        {blocked && (
          <g transform="translate(270, 118) rotate(-8)">
            <rect x="-112" y="-20" width="224" height="40" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2.4" />
            <text x="0" y="6" textAnchor="middle" fontSize="14" fontWeight="700" letterSpacing="1.4" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-sans)">
              RELEASE BLOCKED
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}
