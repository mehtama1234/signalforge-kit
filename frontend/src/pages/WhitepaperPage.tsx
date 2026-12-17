import React from "react";
import {
  BoundaryNote,
  Button,
  Card,
  OpeningBand,
  StatStrip,
  StatusTag
} from "@mehtama1234/signal-desk-ui";
import { BarChart } from "@mehtama1234/signal-desk-ui/charts";

interface Props {
  onNavigate: (page: "showcase" | "robosafe" | "finaudit" | "iot" | "medreg" | "biotrial" | "toolchain" | "security" | "pricing") => void;
  onDownloadWhitepaperPdf: (filename: string, title: string, verdict: string, lines: string[]) => void;
}

const AUDIT_TRACKS = [
  { x: 18, num: "01", title: "Live DB & RLS", metric: "0 leaked rows", line1: "Postgres 16 FORCE RLS", line2: "+ rollback drill" },
  { x: 182, num: "02", title: "Real Sockets", metric: "429/503 retry", line1: "Live localhost HTTP/SSE", line2: "+ secret scrub" },
  { x: 346, num: "03", title: "Browser & a11y", metric: "0 violations", line1: "WCAG 2.1 AA · 0 console", line2: "0 horizontal overflow" },
  { x: 510, num: "04", title: "Burst Load", metric: "29.5 ms p50", line1: "100 concurrent runs", line2: "+ clean install check" },
  { x: 674, num: "05", title: "Containers", metric: "Non-root UID", line1: "Multi-stage Docker", line2: "strict CSP · K8s ready" }
];

export function WhitepaperPage({ onNavigate, onDownloadWhitepaperPdf }: Props) {
  const downloadSummary = () => {
    onDownloadWhitepaperPdf(
      "signalforge_architecture_whitepaper.pdf",
      "SignalForge Kit — Architecture & Empirical Audit Whitepaper",
      "EMPIRICALLY_VERIFIED_v2.1",
      [
        "Thesis: One 46-module zero-dependency core powers five regulated verticals.",
        "Track 1 (Database): Postgres 16 FORCE RLS verified (Org A cannot read Org B).",
        "Track 2 (Wire-Level): Real HTTP/SSE retry, circuit-breaker, and PII redaction.",
        "Track 3 (Frontend): 0 console errors, 0 WCAG 2.1 AA issues, 0 overflow.",
        "Track 4 (Load): p50 = 29.5 ms, p95 = 48.2 ms under 100-request burst.",
        "Track 5 (Release): Non-root multi-stage Docker, strict CSP, reversible migrations.",
        "Mutation testing: 7 of 7 critical safety mutations killed automatically."
      ]
    );
  };

  return (
    <>
      <OpeningBand
        kicker="WHITEPAPER & EMPIRICAL AUDIT READER · SIGNALFORGE KIT v2.1"
        title={
          <>
            Why one zero-dependency safety engine <em>beats five fragile SaaS tools</em>
          </>
        }
        dek="A plain-English technical monograph explaining how five regulated industries share the exact same 46-module core, why zero external runtime packages matters in high-stakes audits, and what our live tests actually measured."
        readFirstHref="#whitepaper-boundary"
        value="29.5 ms"
        condition="Measured median response time under a 100-request live burst — fast enough to sit inside every CI build without slowing engineers down."
        tag={<StatusTag kind="public">EMPIRICAL AUDIT · 5 TRACKS</StatusTag>}
        scale={{ value: 100, max: 100 }}
        scaleNote="All figures below come from real local builds, real Postgres 16 databases, and real headless browser runs."
        doesNotEstablish={[
          "Not a third-party SOC 2, ISO, or FDA clearance — it documents our own empirical engineering measurements so your team can re-run them."
        ]}
      />

      <StatStrip
        items={[
          { label: "Zero-PyPI Core Modules", value: "46" },
          { label: "Passing Test Suites", value: "71" },
          { label: "Critical Mutations Killed", value: "7 / 7" },
          { label: "Live Burst Latency (p50)", value: "29.5 ms" }
        ]}
      />

      {/* CHAPTER 1: EMPIRICAL CHARTS SIDE BY SIDE */}
      <section className="sfs-grid-2">
        <Card title="1. Measured speed under a 100-request burst" kicker="Real localhost benchmark · Lower is better">
          <BarChart
            title="Live API response time across 100 concurrent safety checks (ms)"
            unit="ms"
            max={250}
            ticks={[0, 50, 100, 150, 200, 250]}
            axisTitle="Milliseconds (ms)"
            bars={[
              { label: "Median (p50)", value: 29.5, status: "public" },
              { label: "90th percentile (p90)", value: 42.1, status: "public" },
              { label: "95th percentile (p95)", value: 48.2, status: "reading" },
              { label: "99th percentile (p99)", value: 64.1, status: "reading" },
              { label: "CI timeout budget", value: 250, status: "illustrative", example: true }
            ]}
          />
        </Card>

        <Card title="2. Third-party packages your security team must audit" kicker="Supply-chain surface · Zero means nothing breaks upstream">
          <BarChart
            title="External runtime packages installed before first check (count)"
            unit="packages"
            max={160}
            ticks={[0, 40, 80, 120, 160]}
            axisTitle="External runtime packages"
            bars={[
              { label: "Typical web compliance app", value: 148, status: "illustrative", example: true },
              { label: "Cloud workflow platform", value: 92, status: "illustrative", example: true },
              { label: "Custom script + pandas", value: 41, status: "illustrative", example: true },
              { label: "SignalForge Kit core", value: 0, status: "public" }
            ]}
          />
        </Card>
      </section>

      {/* CHAPTER 2: 5-TRACK EMPIRICAL AUDIT CUTAWAY */}
      <Card title="3. Five-Track Production Readiness Audit — What We Actually Proved" kicker="No in-memory mocks · Every seam tested against real infrastructure">
        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 840 184"
            width="100%"
            style={{
              minWidth: 680,
              display: "block",
              borderRadius: 4,
              border: "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Five-track empirical production readiness audit diagram covering Postgres RLS, live sockets, browser accessibility, burst load, and non-root containers"
          >
            <text x="18" y="23" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              EMPIRICAL VERIFICATION PIPELINE · REPRODUCIBLE COMMANDS PUBLISHED IN DOCS/PRODUCTION_AUDIT_REPORT.MD
            </text>

            {/* Connecting horizontal rail */}
            <line x1="90" y1="102" x2="750" y2="102" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" strokeDasharray="4 4" opacity="0.45" />

            {AUDIT_TRACKS.map((t) => (
              <g key={t.num}>
                <rect x={t.x} y="42" width="148" height="122" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
                <rect x={t.x} y="42" width="148" height="24" rx="4" fill="var(--sd-sand, #ece4d5)" />
                <text x={t.x + 10} y="58" fontSize="10" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
                  TRACK {t.num} · PASS
                </text>
                <text x={t.x + 10} y="86" fontSize="13" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
                  {t.title}
                </text>
                <text x={t.x + 10} y="110" fontSize="14.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
                  {t.metric}
                </text>
                <text x={t.x + 10} y="132" fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {t.line1}
                </text>
                <text x={t.x + 10} y="147" fontSize="10" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
                  {t.line2}
                </text>
              </g>
            ))}
          </svg>
        </div>
      </Card>

      {/* CHAPTER 3: PLAIN-ENGLISH TAKEAWAYS + DOWNLOADABLE PDF */}
      <Card title="4. Read the core principles & verify every claim live" kicker="Four design rules that keep regulated teams out of spreadsheet trouble">
        <div className="sfs-grid-2" style={{ marginBottom: 16 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 14, lineHeight: 1.6 }}>
            <p style={{ margin: 0 }}>
              <strong>1. Never mix computer checks with human judgment.</strong> The computer checks limits in 29 milliseconds and locks the logbook; two real named specialists stamp the final release.
            </p>
            <p style={{ margin: 0 }}>
              <strong>2. Zero external packages means zero surprise breakage.</strong> Running on Python's built-in standard library lets factories and hospitals deploy completely offline.
            </p>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 14, lineHeight: 1.6 }}>
            <p style={{ margin: 0 }}>
              <strong>3. Show honesty on the page.</strong> Every chart states what it does not prove, distinguishes real zeros from unchecked shutdown weeks, and never hides a failure behind a green badge.
            </p>
            <p style={{ margin: 0 }}>
              <strong>4. One core, five vertical desks.</strong> Every security upgrade or PDF fix protects robotics, finance, room sensors, medical devices, and clinical studies at the same time.
            </p>
          </div>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
          <Button variant="primary" onClick={downloadSummary}>
            Download Whitepaper Summary (PDF)
          </Button>
          <Button variant="secondary" onClick={() => onNavigate("toolchain")}>
            Test CLI &amp; SDK →
          </Button>
          <Button variant="secondary" onClick={() => onNavigate("security")}>
            Test Live RLS Wall →
          </Button>
          <Button variant="secondary" onClick={() => onNavigate("pricing")}>
            Build 21-Day Pilot Scope →
          </Button>
        </div>
      </Card>

      <BoundaryNote id="whitepaper-boundary">
        <strong>Reproducibility note:</strong> Every benchmark and audit result in this whitepaper can be re-run locally from the repository using our documented test and load-test scripts.
      </BoundaryNote>
    </>
  );
}
