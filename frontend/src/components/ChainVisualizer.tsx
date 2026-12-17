import React, { useState } from "react";
import { Button, StatusTag } from "@mehtama1234/signal-desk-ui";

export interface ChainRun {
  runId: string;
  passed: boolean;
  summary: string;
  sha256: string;
  ts: string;
  failedRows: number;
}

interface Props {
  startupSlug: string;
  startupName: string;
  runs: ChainRun[];
  chainMsg: string;
  onVerify: () => void;
}

function downloadBlob(filename: string, content: string, mime: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: mime }));
  a.download = filename;
  a.click();
}

export function ChainVisualizer({ startupSlug, startupName, runs, chainMsg, onVerify }: Props) {
  const [tampered, setTampered] = useState(false);

  // Show up to 4 most recent entries in chronological order (oldest -> newest)
  const display = [...runs].slice(0, 4).reverse();

  const exportJson = () => {
    const payload = {
      product: startupName,
      exportedAt: new Date().toISOString(),
      chainIntact: !tampered,
      entries: display.map((r, i) => ({
        index: i + 1,
        runId: r.runId,
        verdict: r.passed ? "PASS" : "STOP",
        summary: r.summary,
        prevSeal: i === 0 ? "GENESIS" : display[i - 1].sha256.slice(0, 12),
        sealSha256: r.sha256,
        timestamp: r.ts
      }))
    };
    downloadBlob(`${startupSlug}_audit_chain.json`, JSON.stringify(payload, null, 2), "application/json");
  };

  const exportCsv = () => {
    const header = "index,run_id,verdict,prev_seal,seal_sha256,timestamp,summary";
    const rows = display.map((r, i) => {
      const prev = i === 0 ? "GENESIS" : display[i - 1].sha256.slice(0, 12);
      const safeSum = `"${r.summary.replace(/"/g, '""')}"`;
      return `${i + 1},${r.runId},${r.passed ? "PASS" : "STOP"},${prev},${r.sha256},${r.ts},${safeSum}`;
    });
    downloadBlob(`${startupSlug}_audit_chain.csv`, [header, ...rows].join("\n"), "text/csv");
  };

  const blockW = 186;
  const gap = 36;
  const startX = 20;
  const svgW = Math.max(760, startX * 2 + display.length * blockW + Math.max(0, display.length - 1) * gap);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 8 }}>
      {/* Action Bar */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Button size="sm" variant="primary" onClick={onVerify}>
            Verify chain
          </Button>
          <Button size="sm" variant="secondary" onClick={() => setTampered((v) => !v)}>
            {tampered ? "Restore real chain" : "Try editing an old record"}
          </Button>
          <Button size="sm" variant="secondary" onClick={exportJson}>
            Download JSON
          </Button>
          <Button size="sm" variant="secondary" onClick={exportCsv}>
            Download CSV
          </Button>
        </div>

        <StatusTag kind={tampered ? "illustrative" : "public"}>
          {tampered
            ? "BROKEN · OLD RECORD CHANGED"
            : chainMsg || `INTACT · ${display.length} LINKED SEALS`}
        </StatusTag>
      </div>

      {/* Visual Linked-Block Chain SVG */}
      <div style={{ overflowX: "auto" }}>
        <svg
          viewBox={`0 0 ${svgW} 186`}
          width="100%"
          style={{
            minWidth: 640,
            display: "block",
            borderRadius: 4,
            border: tampered ? "2px double var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
            background: "var(--sd-card, #fbf7f0)"
          }}
          role="img"
          aria-label={
            tampered
              ? "Tampered logbook chain showing broken links after editing record 1"
              : `Verified hash-chained logbook showing ${display.length} linked records`
          }
        >
          <text x="20" y="23" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
            {tampered
              ? "TAMPER TEST ACTIVE · CHANGING 1 DIGIT IN RECORD #1 BREAKS EVERY SEAL AFTER IT"
              : "LOCKED LOGBOOK CHAIN · EACH NEW RECORD LOCKS IN THE FINGERPRINT OF THE ONE BEFORE IT"}
          </text>

          {display.map((r, i) => {
            const x = startX + i * (blockW + gap);
            const isTamperSource = tampered && i === 0;
            const isBrokenDownstream = tampered && i > 0;
            const borderColor = tampered ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)";
            const sealCode = isTamperSource
              ? `ff99${r.sha256.slice(4, 10)}`
              : r.sha256.slice(0, 10);
            const prevCode = i === 0 ? "START" : display[i - 1].sha256.slice(0, 8);

            return (
              <g key={`${r.runId}-${i}`}>
                {/* Connector Arrow from previous block */}
                {i > 0 && (
                  <g>
                    <line
                      x1={x - gap + 2}
                      y1={104}
                      x2={x - 6}
                      y2={104}
                      stroke={tampered ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
                      strokeWidth={tampered ? 2.2 : 1.8}
                      strokeDasharray={tampered ? "4 3" : undefined}
                    />
                    {tampered ? (
                      <text x={x - gap / 2} y={96} textAnchor="middle" fontSize="13" fontWeight="700" fill="var(--sd-rust, #9a4a22)">
                        ✕
                      </text>
                    ) : (
                      <polygon points={`${x - 2},104 ${x - 9},99 ${x - 9},109`} fill="var(--sd-ink, #2b2622)" />
                    )}
                  </g>
                )}

                {/* Record Block */}
                <rect
                  x={x}
                  y={40}
                  width={blockW}
                  height={126}
                  rx="4"
                  fill={isTamperSource ? "var(--sd-sand, #ece4d5)" : "var(--sd-card, #fbf7f0)"}
                  stroke={borderColor}
                  strokeWidth={tampered ? 2 : 1.4}
                  strokeDasharray={isBrokenDownstream ? "5 3" : undefined}
                />

                {/* Top Header Strip */}
                <rect
                  x={x}
                  y={40}
                  width={blockW}
                  height={24}
                  rx="4"
                  fill={tampered ? "var(--sd-rust, #9a4a22)" : "var(--sd-sand, #ece4d5)"}
                />
                <text
                  x={x + 10}
                  y={56}
                  fontSize="10.5"
                  fontWeight="700"
                  fill={tampered ? "#fbf7f0" : "var(--sd-ink, #2b2622)"}
                  fontFamily="var(--sd-sans)"
                >
                  {isTamperSource
                    ? "RECORD #1 · EDITED!"
                    : isBrokenDownstream
                      ? `RECORD #${i + 1} · LINK BROKEN`
                      : `RECORD #${i + 1} · ${r.passed ? "PASS" : "STOP"}`}
                </text>

                {/* Prev Link */}
                <text x={x + 10} y={82} fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
                  Prev: {prevCode}
                </text>

                {/* Current Seal */}
                <text x={x + 10} y={99} fontSize="10.5" fontWeight="700" fill={tampered ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-mono)">
                  Seal: {sealCode}…
                </text>

                {/* Short plain summary */}
                <text x={x + 10} y={122} fontSize="11" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
                  {r.summary.slice(0, 26)}
                  {r.summary.length > 26 ? "…" : ""}
                </text>

                {/* Timestamp footer */}
                <text x={x + 10} y={152} fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
                  {r.runId} · {r.ts.slice(0, 14)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Plain-English takeaway */}
      <p style={{ margin: 0, fontSize: 12.5, color: "var(--sd-muted, #5a5047)", lineHeight: 1.5 }}>
        {tampered
          ? "See how changing Record #1's seal to ff99… breaks the link to every newer record? That is why an auditor can trust the logbook without trusting any single person's spreadsheet."
          : "Every entry locks in the digital fingerprint of the entry before it. Try clicking 'Try editing an old record' above to watch how tampering immediately breaks the chain."}
      </p>
    </div>
  );
}
