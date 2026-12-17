import React, { useState } from "react";
import {
  BoundaryNote,
  Button,
  Card,
  OpeningBand,
  StatStrip,
  StatusTag
} from "@mehtama1234/signal-desk-ui";

interface Props {
  onDownloadScopePdf: (filename: string, title: string, verdict: string, lines: string[]) => void;
}

const PRODUCTS = [
  { id: "robosafe", name: "RoboSafe · Factory robots", limit: "150 N wrist cap" },
  { id: "finaudit", name: "FinAudit · Company books", limit: "$0.00 exact cent match" },
  { id: "iot", name: "IoT QC · Room sensors", limit: "2.0% drift pause" },
  { id: "medreg", name: "MedReg · Medical wearables", limit: "41.0 °C heat cap" },
  { id: "biotrial", name: "BioTrial · Clinical studies", limit: "0 bytes raw patient names" }
];

const TIERS = [
  {
    num: 1,
    kicker: "SELF-HOSTED · ZERO DEPS",
    name: "Open Core CLI & SDK",
    price: "$0",
    cadence: "forever · MIT / local",
    summary: "Run all 5 rule engines, the local logbook, and Exit 0/2 CI gates on your own laptop or factory server.",
    bullets: [
      "All 46 zero-dependency core modules",
      "Unlimited local CSV checks & JUnit XML",
      "SHA-256 chained logbook & PDF export",
      "Zero external cloud accounts required"
    ]
  },
  {
    num: 2,
    kicker: "MOST COMMON FIRST STEP",
    name: "Single-Site 21-Day Pilot",
    price: "$1,800",
    cadence: "per month · up to 25 seats",
    summary: "Pick one painful check, run real files side by side with your spreadsheets, and hand a signed PDF to your auditor in Week 3.",
    bullets: [
      "1 vertical product tuned to your site limits",
      "Two-person specialist sign-off desk",
      "Postgres 16 RLS isolation & HMAC webhooks",
      "Week-1 setup & live auditor walkthrough"
    ]
  },
  {
    num: 3,
    kicker: "ALL 5 PRODUCTS · MULTI-SITE",
    name: "Full Platform License",
    price: "$4,500",
    cadence: "per month · unlimited sites",
    summary: "Run robotics, accounting, room sensors, medical hardware, and clinical studies on one shared, air-gap-ready platform.",
    bullets: [
      "All 5 vertical desks + custom rule thresholds",
      "Air-gapped Docker / Kubernetes or managed cloud",
      "Multi-company Row-Level Security & RBAC",
      "Dedicated onboarding & quarterly audit review"
    ]
  }
];

export function PilotPricingPage({ onDownloadScopePdf }: Props) {
  const [selected, setSelected] = useState<string[]>(["robosafe"]);
  const [hosting, setHosting] = useState<"airgap" | "cloud">("airgap");

  const toggleProduct = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? (prev.length > 1 ? prev.filter((x) => x !== id) : prev) : [...prev, id]));
  };

  const recommendedTier = selected.length === 1 ? "Single-Site 21-Day Pilot ($1,800 / mo)" : "Full Platform License ($4,500 / mo)";

  const downloadPlan = () => {
    const names = PRODUCTS.filter((p) => selected.includes(p.id)).map((p) => `${p.name} (${p.limit})`);
    onDownloadScopePdf(
      "signalforge_21day_pilot_scope.pdf",
      "SignalForge Kit — 21-Day Pilot Scope Sheet",
      "PILOT_SCOPE_READY",
      [
        `Recommended Tier: ${recommendedTier}`,
        `Deployment Mode: ${hosting === "airgap" ? "Air-gapped / Self-hosted on your own server" : "Managed isolated cloud (Postgres 16 RLS)"}`,
        `Selected Products (${names.length}):`,
        ...names,
        "Week 1: Install engine and save your real site safety/audit limits.",
        "Week 2: Run real daily files side by side with existing spreadsheets.",
        "Week 3: Enable two-person sign-off and hand first locked PDF to auditor."
      ]
    );
  };

  return (
    <>
      <OpeningBand
        kicker="PILOT & PRICING · CLEAR SCOPE, NO SURPRISE FEES"
        title={
          <>
            Start free on your laptop, <em>prove it on one real file in 21 days</em>
          </>
        }
        dek="No six-month consulting contracts or hidden per-check fees. Run the zero-dependency engine yourself for free, or launch a guided 3-week pilot on one real workflow."
        readFirstHref="#pricing-boundary"
        value="21 days"
        condition="From first install to a real two-person signed PDF in your auditor's hands."
        tag={<StatusTag kind="public">TRANSPARENT PRICING</StatusTag>}
        scale={{ value: 100, max: 100 }}
        scaleNote="Cancel after Week 3 if your team does not see measurable hours saved."
        doesNotEstablish={[
          "External CPA, FDA, or notified-body review fees billed separately by your third-party assessor."
        ]}
      />

      {/* 3 PLAIN-ENGLISH PRICING TIERS */}
      <div className="sfs-grid-3">
        {TIERS.map((t) => (
          <Card key={t.num} number={t.num} kicker={t.kicker} title={t.name}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 8, margin: "4px 0 10px" }}>
              <span style={{ fontFamily: "var(--sd-serif)", fontSize: 34, fontWeight: 700, color: "var(--sd-rust, #9a4a22)" }}>
                {t.price}
              </span>
              <span style={{ fontSize: 12.5, color: "var(--sd-muted, #5a5047)" }}>{t.cadence}</span>
            </div>
            <p style={{ margin: "0 0 12px", fontSize: 13.5, lineHeight: 1.5, color: "var(--sd-muted, #5a5047)" }}>
              {t.summary}
            </p>
            <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13.5, lineHeight: 1.7 }}>
              {t.bullets.map((b) => (
                <li key={b}>{b}</li>
              ))}
            </ul>
          </Card>
        ))}
      </div>

      {/* INTERACTIVE 21-DAY PILOT SCOPE BUILDER */}
      <Card title="Build your own 21-day pilot scope sheet" kicker="Interactive planner · Prints a clean 1-page PDF for your manager or IT team">
        <div className="sfs-grid-2">
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, letterSpacing: "0.05em", color: "var(--sd-muted)", marginBottom: 8 }}>
              1. WHICH PRODUCTS DO YOU WANT TO TEST?
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 16 }}>
              {PRODUCTS.map((p) => {
                const checked = selected.includes(p.id);
                return (
                  <label
                    key={p.id}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "8px 12px",
                      borderRadius: 4,
                      border: checked ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                      background: checked ? "var(--sd-sand, #ece4d5)" : "var(--sd-card, #fbf7f0)",
                      cursor: "pointer",
                      fontSize: 13.5
                    }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 8, fontWeight: 600 }}>
                      <input type="checkbox" checked={checked} onChange={() => toggleProduct(p.id)} />
                      {p.name}
                    </span>
                    <span style={{ fontSize: 11.5, fontFamily: "var(--sd-mono)", color: "var(--sd-muted)" }}>{p.limit}</span>
                  </label>
                );
              })}
            </div>

            <div style={{ fontSize: 12, fontWeight: 700, letterSpacing: "0.05em", color: "var(--sd-muted)", marginBottom: 8 }}>
              2. WHERE WILL IT RUN?
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <Button size="sm" variant={hosting === "airgap" ? "primary" : "secondary"} onClick={() => setHosting("airgap")}>
                Air-gapped / Your own server
              </Button>
              <Button size="sm" variant={hosting === "cloud" ? "primary" : "secondary"} onClick={() => setHosting("cloud")}>
                Managed isolated cloud
              </Button>
            </div>
          </div>

          <div
            style={{
              background: "var(--sd-sand, #ece4d5)",
              border: "1px solid var(--sd-line, #d8cfc0)",
              borderRadius: 4,
              padding: "18px 20px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 14
            }}
          >
            <div>
              <StatusTag kind="public">YOUR PILOT SUMMARY</StatusTag>
              <h3 style={{ margin: "10px 0 6px", fontFamily: "var(--sd-serif)", fontSize: 21 }}>
                {recommendedTier}
              </h3>
              <p style={{ margin: "0 0 12px", fontSize: 13.5, lineHeight: 1.5, color: "var(--sd-muted)" }}>
                {hosting === "airgap"
                  ? "Runs inside your own network or factory server using our zero-dependency Python package and non-root Docker image."
                  : "Runs on isolated Postgres 16 Row-Level Security workspaces with automatic daily backups and HMAC webhooks."}
              </p>
              <StatStrip
                items={[
                  { label: "Products selected", value: String(selected.length) },
                  { label: "Target timeline", value: "21 days" }
                ]}
              />
            </div>

            <div>
              <Button variant="primary" onClick={downloadPlan}>
                Download 1-Page Pilot Scope Sheet (PDF)
              </Button>
            </div>
          </div>
        </div>
      </Card>

      <BoundaryNote id="pricing-boundary">
        <strong>No lock-in guarantee:</strong> Your locked logbook exports to plain JSON, CSV, and standard PDF files at any time — you never lose access to your own historical audit records.
      </BoundaryNote>
    </>
  );
}
