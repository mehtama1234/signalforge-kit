import React, { useState } from "react";
import {
  BoundaryNote,
  Button,
  Card,
  OpeningBand,
  StatStrip,
  StatusTag
} from "@mehtama1234/signal-desk-ui";
import { SparkTable } from "@mehtama1234/signal-desk-ui/charts";

interface Props {
  onNavigate: (page: "robosafe" | "finaudit" | "iot" | "medreg" | "biotrial" | "toolchain" | "security") => void;
}

export function LiveOpsPage({ onNavigate }: Props) {
  const [alertFired, setAlertFired] = useState(false);
  const [alertCount, setAlertCount] = useState(0);

  const fireWebhook = () => {
    setAlertFired(true);
    setAlertCount((c) => c + 1);
  };

  return (
    <>
      <OpeningBand
        kicker="LIVE OPERATOR CONTROL ROOM · HEALTH · TRENDS · SIGNED WEBHOOKS"
        title={
          <>
            Watch all five safety engines <em>from one calm control room</em>
          </>
        }
        dek="Operations leads see weekly check volume across every product on one honest scale, verify live service readiness, and test signed failure alerts before anything goes to production."
        readFirstHref="#ops-boundary"
        value="200 OK"
        condition="Live /healthz and /readyz checks passing across API, background worker, and Postgres 16 RLS pool."
        tag={<StatusTag kind="public">ALL 5 ENGINES READY</StatusTag>}
        scale={{ value: 100, max: 100 }}
        scaleNote="Zero stuck background jobs · 29.5 ms median burst response · HMAC-SHA256 webhook signing active."
        doesNotEstablish={[
          "Not a replacement for your existing Prometheus, Datadog, or PagerDuty on-call schedule — SignalForge feeds signed alerts into them."
        ]}
      />

      <StatStrip
        items={[
          { label: "Liveness (/healthz)", value: "200 OK" },
          { label: "Readiness (/readyz)", value: "200 OK" },
          { label: "Worker Queue", value: "0 stuck" },
          { label: "Webhook Signing", value: "HMAC-SHA256" }
        ]}
      />

      {/* 8-WEEK SHARED-SCALE SPARKTABLE ACROSS ALL 5 PRODUCTS */}
      <Card title="8-week sealed checks across all five products" kicker="One honest shared scale · Click any row to open its full weekly chart">
        <SparkTable
          title="Weekly sealed safety & audit checks by product (runs)"
          unit="runs"
          max={40}
          x={["Wk 1", "Wk 2", "Wk 3", "Wk 4", "Wk 5", "Wk 6", "Wk 7", "Wk 8"]}
          rowHead="Product"
          totalLabel="8-week total"
          shapeHead="Wk 1 to Wk 8"
          initialOpen="robosafe"
          sortLine
          example
          rows={[
            { key: "iot", label: "IoT QC · Room sensors", values: [28, 31, 30, 34, 32, 35, 36, 38], status: "public", sub: "24/7 hourly drift checks" },
            { key: "robosafe", label: "RoboSafe · Factory robots", values: [12, 14, 15, 13, 18, 17, 19, 22], status: "public", sub: "Firmware release gates" },
            { key: "biotrial", label: "BioTrial · Clinical studies", values: [9, 11, 10, 14, 12, 15, 16, 18], status: "reading", sub: "Zero-PHI site exports" },
            { key: "medreg", label: "MedReg · Medical wearables", values: [6, 8, 7, 9, 10, 11, 9, 12], status: "reading", sub: "Thermal & leakage lab runs" },
            { key: "finaudit", label: "FinAudit · Company books", values: [4, 4, 5, 6, 4, 5, 6, 8], status: "reading", sub: "Close & wire checks" }
          ]}
        />
      </Card>

      {/* INTERACTIVE SIGNED WEBHOOK PIPELINE SIMULATOR */}
      <Card title="Live Alert & Webhook Simulator (HMAC-SHA256)" kicker="Test what fires to Slack, PagerDuty, or your factory PLC when a rule breaks">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Button size="sm" variant="primary" onClick={fireWebhook}>
              Fire test run.blocked webhook
            </Button>
            {alertFired && (
              <Button size="sm" variant="secondary" onClick={() => setAlertFired(false)}>
                Reset alert
              </Button>
            )}
          </div>
          <StatusTag kind={alertFired ? "illustrative" : "public"}>
            {alertFired ? `DELIVERED #${alertCount} · 200 OK (18 ms)` : "STANDBY · HMAC SIGNER READY"}
          </StatusTag>
        </div>

        <div style={{ overflowX: "auto", marginBottom: 12 }}>
          <svg
            viewBox="0 0 840 154"
            width="100%"
            style={{
              minWidth: 660,
              display: "block",
              borderRadius: 4,
              border: alertFired ? "2px double var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Webhook delivery flow from SignalForge Core through HMAC-SHA256 signer to Slack, PagerDuty, and Factory PLC"
          >
            <text x="18" y="23" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              AUTOMATIC FAILURE DISPATCH · EVERY PAYLOAD SIGNED SO RECEIVERS VERIFY IT CAME FROM SIGNALFORGE
            </text>

            {/* Box 1: Core Engine */}
            <rect x="20" y="44" width="210" height="86" rx="4" fill="var(--sd-sand, #ece4d5)" stroke={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth={alertFired ? 2 : 1.4} />
            <text x="34" y="68" fontSize="12.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              1. Rule Breach Caught
            </text>
            <text x="34" y="88" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              event: run.blocked
            </text>
            <text x="34" y="108" fontSize="10.5" fontWeight="700" fill={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"} fontFamily="var(--sd-sans)">
              {alertFired ? "J2 torque 184 N > 150 N" : "Waiting for fault event…"}
            </text>

            {/* Arrow 1 -> 2 */}
            <line x1="230" y1="87" x2="296" y2="87" stroke={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth={alertFired ? 2.4 : 1.6} strokeDasharray={alertFired ? undefined : "4 3"} />
            <polygon points="298,87 290,82 290,92" fill={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />

            {/* Box 2: HMAC Signer */}
            <rect x="300" y="44" width="220" height="86" rx="4" fill={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-card, #fbf7f0)"} stroke={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth="1.6" />
            <text x="314" y="68" fontSize="12.5" fontWeight="700" fill={alertFired ? "#fbf7f0" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-serif)">
              2. HMAC-SHA256 Signer
            </text>
            <text x="314" y="88" fontSize="10" fill={alertFired ? "#ece4d5" : "var(--sd-muted, #5a5047)"} fontFamily="var(--sd-mono)">
              X-SignalForge-Sig:
            </text>
            <text x="314" y="108" fontSize="10" fontWeight="700" fill={alertFired ? "#fbf7f0" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-mono)">
              {alertFired ? "sha256=9f82c1e4…a70b" : "ready (per-tenant secret)"}
            </text>

            {/* Arrow 2 -> 3 */}
            <line x1="520" y1="87" x2="586" y2="87" stroke={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth={alertFired ? 2.4 : 1.6} strokeDasharray={alertFired ? undefined : "4 3"} />
            <polygon points="588,87 580,82 580,92" fill={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />

            {/* Box 3: Receivers */}
            <rect x="590" y="44" width="230" height="86" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
            <text x="604" y="68" fontSize="12.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              3. Ops &amp; Floor Receivers
            </text>
            <text x="604" y="88" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              Slack · PagerDuty · PLC Gate
            </text>
            <text x="604" y="108" fontSize="10.5" fontWeight="700" fill={alertFired ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} fontFamily="var(--sd-mono)">
              {alertFired ? "✓ 200 OK · ACK in 18 ms" : "Retries 3x on 429/503"}
            </text>
          </svg>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Button size="sm" variant="secondary" onClick={() => onNavigate("robosafe")}>
            Open RoboSafe Desk →
          </Button>
          <Button size="sm" variant="secondary" onClick={() => onNavigate("toolchain")}>
            Open CLI &amp; CI Gate →
          </Button>
          <Button size="sm" variant="secondary" onClick={() => onNavigate("security")}>
            Inspect RLS Security Wall →
          </Button>
        </div>
      </Card>

      <BoundaryNote id="ops-boundary">
        <strong>Operations scope:</strong> Live webhook retries handle transient 429/503 network errors with exponential backoff and circuit breaking; your on-call team owns downstream receiver endpoints.
      </BoundaryNote>
    </>
  );
}
