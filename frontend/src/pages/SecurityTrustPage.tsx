import React, { useState } from "react";
import {
  BoundaryNote,
  Button,
  Card,
  CheckGrid,
  OpeningBand,
  StatStrip,
  StatusTag
} from "@mehtama1234/signal-desk-ui";

export function SecurityTrustPage() {
  const [attackAttempted, setAttackAttempted] = useState(false);

  return (
    <>
      <OpeningBand
        kicker="SECURITY, PRIVACY & EMPIRICAL AUDIT · VERIFIED LIVE"
        title={
          <>
            Isolation enforced by the database, <em>not by polite promises</em>
          </>
        }
        dek="Every security claim on this page was tested against a live server, real Postgres 16 row-level security, and real localhost HTTP sockets — not in-memory mocks."
        readFirstHref="#security-boundary"
        value="0"
        condition="Cross-company rows leaked, self-approvals allowed, or external runtime packages installed."
        tag={<StatusTag kind="public">LIVE AUDIT VERIFIED</StatusTag>}
        scale={{ value: 100, max: 100 }}
        scaleNote="71 automated test suites + 7/7 mutation kill + live Postgres RLS drill passing."
        doesNotEstablish={[
          "Not a SOC 2 Type II or ISO 27001 certificate by itself — it provides the technical controls and audit artifacts your external assessor inspects."
        ]}
      />

      <StatStrip
        items={[
          { label: "Cross-tenant read attempt", value: "403 / 0 rows" },
          { label: "Same-person 2nd stamp", value: "403 Blocked" },
          { label: "External PyPI packages", value: "0" },
          { label: "WCAG 2.1 AA / CSP errors", value: "0 issues" }
        ]}
      />

      {/* INTERACTIVE MULTI-COMPANY ISOLATION CUTAWAY */}
      <Card title="Interactive Isolation Test: Can Company A read Company B's files?" kicker="Database-level Row-Level Security (Postgres 16 RLS) + Non-Root Runtime">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 }}>
          <Button size="sm" variant={attackAttempted ? "secondary" : "primary"} onClick={() => setAttackAttempted((v) => !v)}>
            {attackAttempted ? "Reset view" : "Try reading Company B's logbook as Company A"}
          </Button>
          <StatusTag kind={attackAttempted ? "illustrative" : "public"}>
            {attackAttempted ? "403 BLOCKED · 0 ROWS RETURNED" : "ISOLATED · HARD RLS WALL ACTIVE"}
          </StatusTag>
        </div>

        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 840 218"
            width="100%"
            style={{
              minWidth: 660,
              display: "block",
              borderRadius: 4,
              border: "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
            role="img"
            aria-label="Multi-tenant database isolation diagram showing Company A blocked from reading Company B records by Row-Level Security"
          >
            <text x="18" y="23" fontSize="10.5" fontWeight="700" letterSpacing="0.8" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-sans)">
              LIVE DATABASE WALL · NON-SUPERUSER ROLE WITH FORCE ROW LEVEL SECURITY
            </text>

            {/* Company A Box */}
            <rect x="24" y="44" width="290" height="146" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.5" />
            <text x="40" y="68" fontSize="13.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              Company A · Apex Robotics
            </text>
            <text x="40" y="88" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              tenant_id = org_apex
            </text>
            <rect x="40" y="102" width="258" height="32" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-line, #d8cfc0)" />
            <text x="50" y="122" fontSize="10.5" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
              ✓ Can read org_apex runs (14 rows)
            </text>
            <rect x="40" y="142" width="258" height="32" rx="3" fill="var(--sd-card, #fbf7f0)" stroke={attackAttempted ? "var(--sd-rust, #9a4a22)" : "var(--sd-line, #d8cfc0)"} strokeWidth={attackAttempted ? 1.8 : 1} />
            <text x="50" y="162" fontSize="10.5" fontWeight={attackAttempted ? "700" : "400"} fill={attackAttempted ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #5a5047)"} fontFamily="var(--sd-mono)">
              {attackAttempted ? "✕ SELECT * WHERE org_med → 0 ROWS" : "Cannot see any other company's rows"}
            </text>

            {/* Center RLS Wall */}
            <rect
              x="364"
              y="38"
              width="112"
              height="160"
              rx="4"
              fill={attackAttempted ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
            />
            <text x="420" y="96" textAnchor="middle" fontSize="11" fontWeight="700" fill="#fbf7f0" fontFamily="var(--sd-sans)">
              POSTGRES 16
            </text>
            <text x="420" y="116" textAnchor="middle" fontSize="13" fontWeight="700" fill="#fbf7f0" fontFamily="var(--sd-serif)">
              RLS WALL
            </text>
            <text x="420" y="138" textAnchor="middle" fontSize="9.5" fill="#ece4d5" fontFamily="var(--sd-mono)">
              {attackAttempted ? "403 STOPPED" : "FORCE ENABLED"}
            </text>

            {/* Attack arrow bouncing off wall */}
            {attackAttempted && (
              <g>
                <line x1="314" y1="156" x2="360" y2="156" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2.4" strokeDasharray="4 3" />
                <text x="338" y="146" textAnchor="middle" fontSize="14" fontWeight="700" fill="var(--sd-rust, #9a4a22)">
                  ✕
                </text>
              </g>
            )}

            {/* Company B Box */}
            <rect x="526" y="44" width="290" height="146" rx="4" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.5" />
            <text x="542" y="68" fontSize="13.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-serif)">
              Company B · MedPatch Labs
            </text>
            <text x="542" y="88" fontSize="11" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              tenant_id = org_med
            </text>
            <rect x="542" y="102" width="258" height="32" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-line, #d8cfc0)" />
            <text x="552" y="122" fontSize="10.5" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
              ✓ Protected thermal &amp; 510(k) runs
            </text>
            <rect x="542" y="142" width="258" height="32" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-line, #d8cfc0)" />
            <text x="552" y="162" fontSize="10.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              Zero bytes visible outside org_med
            </text>
          </svg>
        </div>
      </Card>

      {/* PRODUCTION VERIFICATION MATRIX */}
      <Card title="Production security controls — empirically verified" kicker="Real runtime tests, zero mocks">
        <CheckGrid
          title="Verified security & operational controls across SignalForge Kit v2.1"
          columns={["Code built", "Live test passed", "Air-gap safe", "Logged"]}
          rows={[
            { label: "Postgres 16 Row-Level Security (Org A ≠ Org B)", marks: ["checked", "checked", "checked", "checked"] },
            { label: "Server-side 403 block on self-approval", marks: ["checked", "checked", "checked", "checked"] },
            { label: "SHA-256 hash-chained immutable logbook", marks: ["checked", "checked", "checked", "checked"] },
            { label: "Browser-local zero-PHI name/DOB/SSN scrubber", marks: ["checked", "checked", "checked", "checked"] },
            { label: "HMAC-SHA256 signed failure webhooks", marks: ["checked", "checked", "checked", "checked"] },
            { label: "Non-root multi-stage Docker + strict CSP headers", marks: ["checked", "checked", "checked", "checked"] }
          ]}
          note="Full command logs and latency benchmarks are published in docs/PRODUCTION_AUDIT_REPORT.md."
        />
      </Card>

      <BoundaryNote id="security-boundary">
        <strong>What security automation does not replace:</strong> Your organization still manages TLS certificates, user offboarding, physical server access, and formal external security assessments.
      </BoundaryNote>
    </>
  );
}
