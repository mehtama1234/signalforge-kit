import React, { useMemo, useState } from "react";
import { Button, Card, CheckGrid, NestedBoundaries, StatusTag, Table } from "@mehtama1234/signal-desk-ui";
import { Bullet } from "@mehtama1234/signal-desk-ui/charts";

export type MedScenario = "clean" | "hot_shell" | "stray_current" | "signal_drop";
type DevicePartId = "shell" | "battery" | "coil" | "lead";

export interface MedRegProps {
  thermal: number;
  maxThermal: number;
  stampsCount: number;
  onChangeState: (next: { thermal: number; blocked: boolean; summary: string; failedRows: number; csvText: string }) => void;
}

const REVISIONS = [
  { id: "4.2", label: "Rev 4.2 · Production Patch", baseThermal: 38.4, note: "Latest low-heat copper shield" },
  { id: "4.1", label: "Rev 4.1 · Legacy Battery", baseThermal: 40.2, note: "Thin thermal margin" },
  { id: "4.3-rc1", label: "Rev 4.3-rc1 · High-Power Radio", baseThermal: 42.1, note: "Overheats under load" }
];

export function MedRegExperience({ thermal, maxThermal, stampsCount, onChangeState }: MedRegProps) {
  const [revId, setRevId] = useState<string>("4.2");
  const [scenario, setScenario] = useState<MedScenario>(thermal >= maxThermal ? "hot_shell" : "clean");
  const [selectedPart, setSelectedPart] = useState<DevicePartId>("shell");

  const rev = REVISIONS.find((r) => r.id === revId) || REVISIONS[0];

  const selectRev = (r: (typeof REVISIONS)[number]) => {
    setRevId(r.id);
    const hot = r.baseThermal >= maxThermal;
    setScenario(hot ? "hot_shell" : "clean");
    onChangeState({
      thermal: r.baseThermal,
      blocked: hot,
      summary: hot
        ? `Rev ${r.id} locked: peak shell heat ${r.baseThermal.toFixed(1)} °C >= ${maxThermal.toFixed(1)} °C.`
        : `Rev ${r.id} passed lab safety check (${r.baseThermal.toFixed(1)} °C shell, 2.1 µA).`,
      failedRows: hot ? 1 : 0,
      csvText: `rev,shell_c,leakage_ua,drops\n${r.id},${r.baseThermal},2.1,0`
    });
  };

  const model = useMemo(() => {
    const shellC = scenario === "hot_shell" ? 43.6 : thermal;
    const batteryC = scenario === "hot_shell" ? 40.4 : 37.2;
    const coilC = scenario === "signal_drop" ? 39.8 : 38.6;
    const leadUa = scenario === "stray_current" ? 13.4 : 2.1;
    const drops = scenario === "signal_drop" ? 3 : 0;

    const hotFail = shellC >= maxThermal;
    const leakFail = leadUa >= 10.0;
    const dropFail = drops > 0;
    const blocked = hotFail || leakFail || dropFail;

    const parts: Record<DevicePartId, { name: string; reading: string; limit: string; ok: boolean; why: string }> = {
      shell: {
        name: "Outer Shell (Touches Skin)",
        reading: `${shellC.toFixed(1)} °C`,
        limit: `Below ${maxThermal.toFixed(1)} °C`,
        ok: !hotFail,
        why: hotFail
          ? `Shell reached ${shellC.toFixed(1)} °C — too hot to sit safely against a patient's skin.`
          : `Stays at ${shellC.toFixed(1)} °C — ${(maxThermal - shellC).toFixed(1)} degrees cooler than the burn limit.`
      },
      battery: {
        name: "Sealed Battery Cell",
        reading: `${batteryC.toFixed(1)} °C`,
        limit: `Below ${maxThermal.toFixed(1)} °C`,
        ok: batteryC < maxThermal,
        why: "Sits behind a heat shield so charging warmth stays away from the patient side."
      },
      coil: {
        name: "Wireless Antenna Coil",
        reading: `${drops} signal drops`,
        limit: "0 drops allowed",
        ok: !dropFail,
        why: dropFail
          ? `Lost ${drops} readings during radio noise test — nurse monitor could miss an alert.`
          : "Held steady with 0 dropped readings even next to hospital radio noise."
      },
      lead: {
        name: "Patient Skin Lead",
        reading: `${leadUa.toFixed(1)} µA`,
        limit: "Below 10.0 µA",
        ok: !leakFail,
        why: leakFail
          ? `Stray current hit ${leadUa.toFixed(1)} µA — above the 10 µA shock safety wall.`
          : "Insulation blocks stray current; measured 2.1 µA (nearly 5× safer than limit)."
      }
    };

    return { shellC, batteryC, coilC, leadUa, drops, hotFail, leakFail, dropFail, blocked, parts };
  }, [scenario, thermal, maxThermal]);

  const activePart = model.parts[selectedPart];

  const applyScenario = (next: MedScenario) => {
    setScenario(next);
    if (next === "clean") {
      setSelectedPart("shell");
      onChangeState({
        thermal: 38.4,
        blocked: false,
        summary: "All 4 lab safety rules passed (38.4 °C shell, 2.1 µA stray current, 0 signal drops).",
        failedRows: 0,
        csvText: "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,2.1,38.4,0\nREQ-002,2.1,38.4,0"
      });
    } else if (next === "hot_shell") {
      setSelectedPart("shell");
      onChangeState({
        thermal: 43.6,
        blocked: true,
        summary: `Folder locked: Outer shell hit 43.6 °C (past the ${maxThermal.toFixed(1)} °C skin heat limit).`,
        failedRows: 1,
        csvText: "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,2.1,38.4,0\nREQ-002,2.1,43.6,0"
      });
    } else if (next === "stray_current") {
      setSelectedPart("lead");
      onChangeState({
        thermal: 38.4,
        blocked: true,
        summary: "Folder locked: Skin lead leaked 13.4 µA of stray current (past the 10.0 µA wall).",
        failedRows: 1,
        csvText: "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,13.4,38.4,0\nREQ-002,2.1,38.4,0"
      });
    } else {
      setSelectedPart("coil");
      onChangeState({
        thermal: 38.4,
        blocked: true,
        summary: "Folder locked: Wireless coil dropped 3 readings during radio interference test.",
        failedRows: 1,
        csvText: "req_id,leakage_ua,thermal_c,emc_drops\nREQ-001,2.1,38.4,0\nREQ-003,2.1,38.6,3"
      });
    }
  };

  const wavePts = model.hotFail
    ? "18,88 78,84 138,76 198,62 248,18 308,52 368,74 428,80 462,78"
    : "18,88 78,84 138,80 198,76 248,68 308,74 368,78 428,80 462,78";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. REVISION SWITCHER + FOUR PLAIN-WORD SAFETY GATES */}
      <Card title={`Wearable Patient Monitor · ${rev.label}`} kicker={`${rev.note} · Every safety rule must pass before the folder unlocks`}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          {REVISIONS.map((r) => {
            const active = r.id === revId;
            return (
              <button
                key={r.id}
                type="button"
                onClick={() => selectRev(r)}
                aria-pressed={active}
                style={{
                  padding: "6px 12px",
                  borderRadius: 99,
                  border: active ? "1.5px solid var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
                  background: active ? "var(--sd-ink, #2b2622)" : "var(--sd-card, #fbf7f0)",
                  color: active ? "var(--sd-paper, #f3ede2)" : "var(--sd-ink, #2b2622)",
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: "pointer"
                }}
              >
                {r.label}
              </button>
            );
          })}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10, marginBottom: 14 }}>
          {[
            { step: "1. Skin heat", state: model.hotFail ? "TOO HOT" : "SAFE", ok: !model.hotFail, detail: `${model.shellC.toFixed(1)} °C vs ${maxThermal.toFixed(1)} °C` },
            { step: "2. Stray current", state: model.leakFail ? "LEAK FAULT" : "SAFE", ok: !model.leakFail, detail: `${model.leadUa.toFixed(1)} µA vs 10.0 µA` },
            { step: "3. Radio signal", state: model.dropFail ? "DROPPED" : "STEADY", ok: !model.dropFail, detail: `${model.drops} drops (0 allowed)` },
            { step: "4. Filing folder", state: model.blocked ? "LOCKED" : "READY TO SIGN", ok: !model.blocked, detail: model.blocked ? "Fix lab fault first" : "Waiting on 2 people" }
          ].map((g) => (
            <div
              key={g.step}
              style={{
                padding: "10px 12px",
                borderRadius: 6,
                border: g.ok ? "1px solid var(--sd-rule, #dccfba)" : "3px double var(--sd-rust, #9a4a22)",
                background: g.ok ? "var(--sd-sand, #ece4d5)" : "rgba(154, 74, 34, 0.10)"
              }}
            >
              <div style={{ fontFamily: "var(--sd-mono)", fontSize: 11, color: "var(--sd-muted)" }}>{g.step}</div>
              <div style={{ fontWeight: 700, fontSize: 13.5, margin: "3px 0", color: g.ok ? "var(--sd-ink)" : "var(--sd-rust, #9a4a22)" }}>{g.state}</div>
              <div style={{ fontFamily: "var(--sd-mono)", fontSize: 11, color: "var(--sd-muted)" }}>{g.detail}</div>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Button variant="primary" onClick={() => applyScenario("clean")}>
            Run Clean Lab Test
          </Button>
          <Button onClick={() => applyScenario("hot_shell")}>Test Too Hot (43.6 °C)</Button>
          <Button onClick={() => applyScenario("stray_current")}>Test Stray Current (13.4 µA)</Button>
          <Button onClick={() => applyScenario("signal_drop")}>Test Signal Drop (3 drops)</Button>
        </div>
      </Card>

      {/* 2. ARCHITECTURAL DEVICE CUTAWAY (CLICKABLE PARTS) + LIVE LAB TRACE */}
      <div className="sfs-grid-2">
        <Card title="Inside the wearable patch · Click a part to inspect" kicker="Scaled cross-section">
          <svg viewBox="0 0 480 198" width="100%" role="img" aria-label="Cross-section cutaway of the wearable medical device showing outer shell, battery, wireless coil, and skin lead" style={{ display: "block", marginBottom: 12 }}>
            <rect x="2" y="2" width="476" height="194" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
            {/* Patient skin line at bottom */}
            <rect x="18" y="152" width="444" height="28" rx="3" fill="var(--sd-sand, #ece4d5)" stroke="var(--sd-rule)" strokeDasharray="4 3" />
            <text x="240" y="170" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill="var(--sd-muted)">
              PATIENT SKIN SURFACE (MAX {maxThermal.toFixed(1)} °C · MAX 10 µA)
            </text>

            {/* Outer Shell */}
            <g style={{ cursor: "pointer" }} onClick={() => setSelectedPart("shell")}>
              <rect
                x="56"
                y="34"
                width="368"
                height="112"
                rx="22"
                fill={model.hotFail ? "rgba(154, 74, 34, 0.12)" : "var(--sd-card, #fbf7f0)"}
                stroke={model.hotFail ? "var(--sd-rust, #9a4a22)" : selectedPart === "shell" ? "var(--sd-ink)" : "var(--sd-muted)"}
                strokeWidth={selectedPart === "shell" || model.hotFail ? "2.6" : "1.5"}
              />
              <text x="74" y="54" fontFamily="IBM Plex Mono, monospace" fontSize="10" fontWeight="600" fill={model.hotFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"}>
                OUTER SHELL · {model.shellC.toFixed(1)} °C
              </text>
            </g>

            {/* Battery Cell */}
            <g style={{ cursor: "pointer" }} onClick={() => setSelectedPart("battery")}>
              <rect
                x="82"
                y="68"
                width="116"
                height="56"
                rx="5"
                fill="var(--sd-sand, #ece4d5)"
                stroke={selectedPart === "battery" ? "var(--sd-ink)" : "var(--sd-muted)"}
                strokeWidth={selectedPart === "battery" ? "2.4" : "1.3"}
              />
              <text x="140" y="92" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="12" fontWeight="600" fill="var(--sd-ink)">
                Battery Cell
              </text>
              <text x="140" y="110" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill="var(--sd-muted)">
                {model.batteryC.toFixed(1)} °C
              </text>
            </g>

            {/* Wireless Coil */}
            <g style={{ cursor: "pointer" }} onClick={() => setSelectedPart("coil")}>
              <rect
                x="216"
                y="68"
                width="108"
                height="56"
                rx="5"
                fill={model.dropFail ? "rgba(154, 74, 34, 0.14)" : "var(--sd-sand, #ece4d5)"}
                stroke={model.dropFail ? "var(--sd-rust, #9a4a22)" : selectedPart === "coil" ? "var(--sd-ink)" : "var(--sd-muted)"}
                strokeWidth={selectedPart === "coil" || model.dropFail ? "2.4" : "1.3"}
              />
              <text x="270" y="92" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="12" fontWeight="600" fill={model.dropFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"}>
                Wireless Coil
              </text>
              <text x="270" y="110" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill={model.dropFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
                {model.drops} drops
              </text>
            </g>

            {/* Patient Skin Lead */}
            <g style={{ cursor: "pointer" }} onClick={() => setSelectedPart("lead")}>
              <rect
                x="342"
                y="76"
                width="64"
                height="76"
                rx="5"
                fill={model.leakFail ? "rgba(154, 74, 34, 0.16)" : "var(--sd-sand, #ece4d5)"}
                stroke={model.leakFail ? "var(--sd-rust, #9a4a22)" : selectedPart === "lead" ? "var(--sd-ink)" : "var(--sd-muted)"}
                strokeWidth={selectedPart === "lead" || model.leakFail ? "2.4" : "1.3"}
              />
              <text x="374" y="106" textAnchor="middle" fontFamily="IBM Plex Sans Condensed, sans-serif" fontSize="11.5" fontWeight="600" fill={model.leakFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"}>
                Skin Lead
              </text>
              <text x="374" y="124" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill={model.leakFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
                {model.leadUa.toFixed(1)} µA
              </text>
            </g>
          </svg>

          <div style={{ padding: "12px 14px", borderRadius: 6, background: "var(--sd-sand, #ece4d5)", border: "1px solid var(--sd-rule)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <strong style={{ fontFamily: "var(--sd-serif)", fontSize: 16 }}>{activePart.name}</strong>
              <StatusTag kind={activePart.ok ? "public" : "illustrative"}>{activePart.ok ? `${activePart.reading} · SAFE` : `${activePart.reading} · FAILED`}</StatusTag>
            </div>
            <p style={{ margin: "0 0 6px", fontSize: 13.5, color: "var(--sd-muted)" }}>{activePart.why}</p>
            <div style={{ fontFamily: "var(--sd-mono)", fontSize: 12 }}>Rule limit: <strong>{activePart.limit}</strong></div>
          </div>
        </Card>

        {/* Live Lab Heat Trace + Pure-Unit Bullet Chart */}
        <Card title="Live lab heat test (°C)" kicker={`Hard cutoff: ${maxThermal.toFixed(1)} °C`}>
          <svg viewBox="0 0 480 118" width="100%" role="img" aria-label="Live lab thermal trace against 41 degree cutoff" style={{ display: "block", marginBottom: 14 }}>
            <rect x="2" y="2" width="476" height="114" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
            <line x1="16" y1="36" x2="464" y2="36" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.5" strokeDasharray="5 4" />
            <text x="460" y="28" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
              {maxThermal.toFixed(1)} °C HARD HEAT LIMIT
            </text>
            <polyline points={wavePts} fill="none" stroke={model.hotFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth="2.5" />
            <circle cx="248" cy={model.hotFail ? 18 : 68} r="5" fill={model.hotFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} />
            <text x="16" y="106" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill={model.hotFail ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
              Peak: {model.shellC.toFixed(1)} °C · {model.hotFail ? "OVER HEAT LIMIT — FOLDER LOCKED" : "COOLER THAN LIMIT — PASS"}
            </text>
          </svg>
          <div className="sfs-slider-row" style={{ marginBottom: 12 }}>
            <label htmlFor="med-heat-slider">
              Sweep Outer Shell Heat: <strong>{model.shellC.toFixed(1)} °C</strong> (Burn Wall: {maxThermal.toFixed(1)} °C)
            </label>
            <input
              id="med-heat-slider"
              type="range"
              min={36.0}
              max={45.0}
              step={0.2}
              value={model.shellC}
              onChange={(e) => {
                const nextT = Number(e.target.value);
                const hot = nextT >= maxThermal;
                setScenario(hot ? "hot_shell" : "clean");
                onChangeState({
                  thermal: nextT,
                  blocked: hot,
                  summary: hot
                    ? `Folder locked: Shell heat swept to ${nextT.toFixed(1)} °C (>= ${maxThermal.toFixed(1)} °C).`
                    : `Lab sweep passed at ${nextT.toFixed(1)} °C shell heat.`,
                  failedRows: hot ? 1 : 0,
                  csvText: `rev,shell_c,leakage_ua\n${rev.id},${nextT},2.1`
                });
              }}
            />
          </div>
          <Bullet
            title={`Surface heat across 3 test spots vs. ${maxThermal.toFixed(1)} °C`}
            unit="°C"
            rows={[
              { label: "Outer Shell", value: model.shellC, target: maxThermal, targetStatus: "agreed", unit: "°C" },
              { label: "Battery Pack", value: model.batteryC, target: maxThermal, targetStatus: "agreed", unit: "°C" },
              { label: "Wireless Coil", value: model.coilC, target: maxThermal, targetStatus: "agreed", unit: "°C" }
            ]}
            bands={[Math.max(34, maxThermal - 3), maxThermal]}
            bandNames={["Cool", "Warm margin", "Too hot"]}
            max={48}
            better="lower"
          />
        </Card>
      </div>

      {/* 3. HONEST SCOPE BOUNDARY (NESTED BOUNDARIES) + CHECK GRID */}
      <div className="sfs-grid-2">
        <Card title="What this lab test proves — and what it does not" kicker="Honest scope boundary">
          <NestedBoundaries
            title="Lab test boundary versus wider real-world approval"
            size="md"
            centre={{ value: `${model.shellC.toFixed(1)} °C`, label: "Lab bench test" }}
            rings={[
              { name: "Hospital room noise", status: model.dropFail ? "failed (3 drops)" : "checked in lab" },
              { name: "Real patient wear (30 days)", status: "not tested yet" },
              { name: "FDA filing clearance", status: "human review required" }
            ]}
          />
        </Card>

        <Card title="Which checks are done vs. waiting on people" kicker="Solid = done · Dashed = waiting">
          <CheckGrid
            title="Safety rules across lab, computer check, quality lead, and doctor"
            columns={["Lab test", "Rule check", "Quality lead", "Doctor"]}
            rows={[
              { label: "Rule 1 · Skin heat", marks: ["checked", model.hotFail ? "notChecked" : "checked", stampsCount >= 1 ? "checked" : "notChecked", stampsCount >= 2 ? "checked" : "notChecked"] },
              { label: "Rule 2 · Stray current", marks: ["checked", model.leakFail ? "notChecked" : "checked", stampsCount >= 1 ? "checked" : "notChecked", stampsCount >= 2 ? "checked" : "notChecked"] },
              { label: "Rule 3 · Radio signal", marks: ["checked", model.dropFail ? "notChecked" : "checked", stampsCount >= 1 ? "checked" : "notChecked", stampsCount >= 2 ? "checked" : "notChecked"] },
              { label: "Rule 4 · Startup check", marks: ["checked", "checked", stampsCount >= 1 ? "checked" : "notChecked", stampsCount >= 2 ? "checked" : "notChecked"] }
            ]}
            note="Empty dashed boxes show exactly where human sign-off is still needed."
          />
        </Card>
      </div>

      {/* 4. SIMPLE SAFETY RULE TABLE */}
      <Card title="All 4 safety rules in plain words" kicker="Linked directly to the filing folder">
        <Table
          caption="Medical device lab safety checks"
          rowKey={(r) => r.id}
          columns={[
            { key: "id", header: "Rule", primary: true },
            { key: "what", header: "What we check" },
            { key: "measured", header: "Lab reading", tone: "number", align: "end" },
            { key: "limit", header: "Hard limit", tone: "number", align: "end" },
            { key: "status", header: "Result", tone: "label" }
          ]}
          rows={[
            { id: "Rule 1", what: "Outer shell stays cool on skin", measured: `${model.shellC.toFixed(1)} °C`, limit: `< ${maxThermal.toFixed(1)} °C`, status: model.hotFail ? "FAILED · LOCKED" : "PASSED" },
            { id: "Rule 2", what: "No stray electric current on lead", measured: `${model.leadUa.toFixed(1)} µA`, limit: "< 10.0 µA", status: model.leakFail ? "FAILED · LOCKED" : "PASSED" },
            { id: "Rule 3", what: "Wireless signal never drops alerts", measured: `${model.drops} drops`, limit: "0 drops", status: model.dropFail ? "FAILED · LOCKED" : "PASSED" },
            { id: "Rule 4", what: "Device software matches signed build", measured: "Exact match", limit: "Exact match", status: "PASSED" }
          ]}
        />
      </Card>
    </div>
  );
}
