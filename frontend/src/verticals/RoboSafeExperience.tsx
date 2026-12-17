import React, { useMemo, useState } from "react";
import { Button, Card, CheckGrid, StatusTag, Table } from "@mehtama1234/signal-desk-ui";
import { Bullet } from "@mehtama1234/signal-desk-ui/charts";

export interface RoboSafeProps {
  torque: number;
  speed: number;
  estopMs: number;
  maxTorque: number;
  onChangeState: (next: { torque: number; speed: number; estopMs: number }) => void;
  onSealRun: (summary: string, passed: boolean, failedRows: number, csvText: string) => void;
}

interface JointInfo {
  id: string;
  name: string;
  prevN: number;
  currN: number;
  speedDeg: number;
  stopMm: number;
  role: string;
  cx: number;
  cy: number;
}

interface CellProfile {
  id: string;
  name: string;
  task: string;
  firmware: string;
  payloadKg: number;
  defaultTorque: number;
  defaultSpeed: number;
  defaultEstop: number;
}

const CELLS: CellProfile[] = [
  { id: "B-04", name: "Cell B-04 · Assembly", task: "Collaborative Pick & Place", firmware: "v2.4.1 → v2.5.0-rc3", payloadKg: 5, defaultTorque: 118, defaultSpeed: 180, defaultEstop: 14 },
  { id: "A-12", name: "Cell A-12 · Packaging", task: "High-Speed Box Palletizer", firmware: "v3.0.4 → v3.1.0-rc1", payloadKg: 12, defaultTorque: 142, defaultSpeed: 235, defaultEstop: 22 },
  { id: "C-07", name: "Cell C-07 · Inspection", task: "Vision Quality Scanner", firmware: "v1.8.2 → v1.9.0-rc2", payloadKg: 3, defaultTorque: 84, defaultSpeed: 145, defaultEstop: 11 }
];

export function RoboSafeExperience({
  torque,
  speed,
  estopMs,
  maxTorque,
  onChangeState,
  onSealRun
}: RoboSafeProps) {
  const [cellId, setCellId] = useState<string>("B-04");
  const [selectedJoint, setSelectedJoint] = useState<string>("J2");
  const [lightCurtainTripped, setLightCurtainTripped] = useState(false);

  const cell = useMemo(() => CELLS.find((c) => c.id === cellId) || CELLS[0], [cellId]);

  const selectCell = (c: CellProfile) => {
    setCellId(c.id);
    setLightCurtainTripped(false);
    onChangeState({ torque: c.defaultTorque, speed: c.defaultSpeed, estopMs: c.defaultEstop });
  };

  const joints: JointInfo[] = useMemo(
    () => [
      { id: "J1", name: "J1 Base Turret", prevN: 92, currN: Math.round(torque * 0.82), speedDeg: 42, stopMm: 18, role: "Swings the whole robot base side to side; heavy momentum during fast turns.", cx: 76, cy: 162 },
      { id: "J2", name: "J2 Shoulder Lift", prevN: 118, currN: torque, speedDeg: Math.round(speed * 0.34), stopMm: Math.round(torque * 0.24), role: "Holds the full arm and part weight; biggest chest-contact push risk for nearby workers.", cx: 146, cy: 96 },
      { id: "J3", name: "J3 Elbow Pitch", prevN: 114, currN: Math.round(torque * 0.91), speedDeg: Math.round(speed * 0.42), stopMm: 26, role: "Reaches forward into the hand-off zone where workers load parts.", cx: 248, cy: 76 },
      { id: "J4", name: "J4 Forearm Roll", prevN: 64, currN: Math.round(torque * 0.52), speedDeg: 85, stopMm: 11, role: "Twists the forearm to line up parts before placing them.", cx: 318, cy: 96 },
      { id: "J5", name: "J5 Wrist Pitch", prevN: 58, currN: Math.round(torque * 0.48), speedDeg: 92, stopMm: 9, role: "Tilts the gripper right next to operator hands.", cx: 368, cy: 112 },
      { id: "J6", name: "J6 Tool Flange", prevN: 44, currN: Math.round(torque * 0.36), speedDeg: 110, stopMm: 6, role: "Applies final gripping force onto the part.", cx: 404, cy: 122 }
    ],
    [torque, speed]
  );

  const activeJoint = joints.find((j) => j.id === selectedJoint) || joints[1];
  const torqueBreach = joints.some((j) => j.currN > maxTorque);
  const speedBreach = speed > 250;
  const estopBreach = estopMs > 50 || lightCurtainTripped;
  const anyBreach = torqueBreach || speedBreach || estopBreach;

  const wallX = Math.max(260, Math.min(390, 150 + (maxTorque / 210) * 240));
  const tipX = Math.min(448, 220 + (torque / 210) * 215);
  const strokeMain = anyBreach ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)";

  // 1.0-second live force waveform trace (12 points: old v2.4 vs new candidate)
  const waveOld = [34, 48, 72, 95, 118, 112, 86, 64, 52, 46, 40, 36];
  const waveNew = useMemo(() => {
    const scale = torque / 118;
    return waveOld.map((v, i) => Math.round(i === 4 || i === 5 ? v * scale : v * (0.85 + 0.15 * scale)));
  }, [torque]);

  const toWavePoints = (vals: number[]) =>
    vals
      .map((v, i) => {
        const x = 44 + (i / (vals.length - 1)) * 412;
        const y = 148 - (Math.min(210, v) / 210) * 116;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");

  const wallY = 148 - (Math.min(210, maxTorque) / 210) * 116;

  const runPreset = (label: string, tq: number, sp: number, es: number, curtain = false) => {
    setLightCurtainTripped(curtain);
    onChangeState({ torque: tq, speed: sp, estopMs: es });
    const passed = tq <= maxTorque && sp <= 250 && es <= 50 && !curtain;
    const failed = (tq > maxTorque ? 1 : 0) + (sp > 250 ? 1 : 0) + (es > 50 || curtain ? 1 : 0);
    const csv = [
      "joint,torque_n,speed_mms,estop_ms",
      `J1,${Math.round(tq * 0.82)},${Math.round(sp * 0.85)},${es}`,
      `J2,${tq},${sp},${es}`,
      `J3,${Math.round(tq * 0.91)},${Math.round(sp * 0.92)},${es}`
    ].join("\n");
    const summary = passed
      ? `${cell.id} · ${label}: Peak ${tq} N <= ${maxTorque} N, ${sp} mm/s, E-stop ${es} ms — SAFE TO FLASH.`
      : `${cell.id} · ${label}: UPDATE BLOCKED (${tq > maxTorque ? `Force ${tq} N > ${maxTorque} N` : ""}${sp > 250 ? ` · Speed ${sp} mm/s > 250` : ""}${es > 50 ? ` · E-stop ${es} ms > 50 ms` : ""}${curtain ? " · Light Curtain Open" : ""}).`;
    onSealRun(summary, passed, failed, csv);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 0. FACTORY FLOOR CELL SWITCHER + 4-STAGE RELEASE GATE */}
      <Card
        title={`${cell.name} · Software Update Check (${cell.firmware})`}
        kicker={`${cell.task} · ${cell.payloadKg} kg payload · Every check must pass before shipping`}
      >
        {/* Multi-cell switcher */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          {CELLS.map((c) => {
            const active = c.id === cellId;
            return (
              <button
                key={c.id}
                type="button"
                onClick={() => selectCell(c)}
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
                {c.name} ({c.payloadKg} kg)
              </button>
            );
          })}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 10, marginBottom: 14 }}>
          {[
            { step: "1. Sensor Log", state: "VERIFIED", ok: true, detail: "6 joints · 1000 Hz" },
            { step: "2. Push & Speed", state: torqueBreach || speedBreach ? "STOPPED" : "VERIFIED", ok: !(torqueBreach || speedBreach), detail: `${torque} N / ${speed} mm/s` },
            { step: "3. Stop Reaction", state: estopBreach ? "STOPPED" : "VERIFIED", ok: !estopBreach, detail: lightCurtainTripped ? "Curtain Open" : `${estopMs} ms vs 50 ms` },
            { step: "4. Robot Update", state: anyBreach ? "LOCKED" : "WAITING ON 2 SIGNERS", ok: !anyBreach, detail: anyBreach ? "Release halted" : "Ready for stamps" }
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
          <Button variant="primary" onClick={() => runPreset("Safe Pick", 118, 180, 14, false)}>
            Safe Pick (118 N)
          </Button>
          <Button onClick={() => runPreset("Caution Margin", 144, 242, 22, false)}>
            Caution Margin (144 N)
          </Button>
          <Button onClick={() => runPreset("Collision Spike", 184, 295, 14, false)}>
            Test Collision Spike (184 N)
          </Button>
          <Button onClick={() => runPreset("E-Stop Lag", 112, 170, 68, false)}>
            Test E-Stop Lag (68 ms)
          </Button>
          <Button onClick={() => runPreset("Light Curtain Trip", 118, 180, 14, true)}>
            Trip Light Curtain
          </Button>
        </div>
      </Card>

      {/* 2. CLICKABLE 6-AXIS WORKCELL CUTAWAY + LIVE 1000 HZ FORCE WAVEFORM */}
      <div className="sfs-grid-2">
        <Card title="Robot arm & worker zone · Click any joint (J1–J6)" kicker="See how close the arm gets to the 150 N wall">
          <svg viewBox="0 0 500 210" width="100%" role="img" aria-label="Interactive 6-axis robot workcell cutaway with human collaborative zone and 150 N stop wall" style={{ display: "block", marginBottom: 12 }}>
            <rect x="2" y="2" width="496" height="206" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
            <rect x={wallX} y="14" width={484 - wallX} height="168" fill={anyBreach ? "rgba(154, 74, 34, 0.14)" : "var(--sd-sand, #ece4d5)"} />
            <line x1={wallX} y1="14" x2={wallX} y2="182" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2" strokeDasharray="5 4" />
            <text x={wallX - 6} y="28" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
              {maxTorque} N HUMAN-CONTACT WALL
            </text>
            <line x1="468" y1="22" x2="468" y2="176" stroke={lightCurtainTripped ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #7d7268)"} strokeWidth={lightCurtainTripped ? "3" : "1.5"} strokeDasharray="3 4" />
            <text x="462" y="174" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill={lightCurtainTripped ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
              {lightCurtainTripped ? "LIGHT CURTAIN TRIPPED" : "LIGHT CURTAIN CLEAR"}
            </text>
            <line x1="16" y1="182" x2="484" y2="182" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
            <rect x="44" y="156" width="64" height="26" rx="3" fill="var(--sd-ink, #2b2622)" />
            <polyline
              points={`76,162 146,96 248,76 318,96 368,112 ${tipX},122`}
              fill="none"
              stroke={strokeMain}
              strokeWidth="6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {joints.map((j) => {
              const cx = j.id === "J6" ? tipX : j.cx;
              const isSel = j.id === selectedJoint;
              const over = j.currN > maxTorque;
              return (
                <g key={j.id} style={{ cursor: "pointer" }} onClick={() => setSelectedJoint(j.id)}>
                  <circle
                    cx={cx}
                    cy={j.cy}
                    r={isSel ? 11 : 8}
                    fill={over ? "var(--sd-rust, #9a4a22)" : isSel ? "var(--sd-ink, #2b2622)" : "var(--sd-card, #fbf7f0)"}
                    stroke={over ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
                    strokeWidth={isSel ? "2.6" : "2"}
                  />
                  <text
                    x={cx}
                    y={j.cy - 14}
                    textAnchor="middle"
                    fontFamily="IBM Plex Mono, monospace"
                    fontSize="9.5"
                    fontWeight={isSel ? "700" : "500"}
                    fill={over ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
                  >
                    {j.id}
                  </text>
                </g>
              );
            })}
            <text x="18" y="198" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill={anyBreach ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
              Selected: {activeJoint.name} ({activeJoint.currN} N) · E-Stop: {estopMs} ms · {anyBreach ? "E-STOP LATCHED" : "CELL CLEAR"}
            </text>
          </svg>

          <div style={{ padding: "12px 14px", borderRadius: 6, background: "var(--sd-sand, #ece4d5)", border: "1px solid var(--sd-rule)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <strong style={{ fontFamily: "var(--sd-serif)", fontSize: 16 }}>{activeJoint.name}</strong>
              <StatusTag kind={activeJoint.currN > maxTorque ? "illustrative" : "public"}>
                {activeJoint.currN > maxTorque ? `${activeJoint.currN} N · OVER WALL` : `${activeJoint.currN} N · SAFE`}
              </StatusTag>
            </div>
            <p style={{ margin: "0 0 8px", fontSize: 13.5, color: "var(--sd-muted)" }}>{activeJoint.role}</p>
            <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontFamily: "var(--sd-mono)", fontSize: 12 }}>
              <span>Previous: {activeJoint.prevN} N</span>
              <span>Candidate: <strong>{activeJoint.currN} N</strong> ({activeJoint.currN - activeJoint.prevN >= 0 ? "+" : ""}{activeJoint.currN - activeJoint.prevN} N)</span>
              <span>Stop distance: {activeJoint.stopMm} mm</span>
            </div>
          </div>
        </Card>

        {/* LIVE 1.0-SECOND FORCE WAVEFORM + SLIDERS */}
        <Card title="Live 1-second contact trace & physical levers" kicker="Old working version (dashed) vs. new candidate (solid) against 150 N wall">
          <svg
            viewBox="0 0 480 176"
            width="100%"
            role="img"
            aria-label={`Live 1-second J2 force trace peaking at ${torque} N against ${maxTorque} N safety limit`}
            style={{
              display: "block",
              marginBottom: 14,
              borderRadius: 4,
              border: torqueBreach ? "2px double var(--sd-rust, #9a4a22)" : "1px solid var(--sd-line, #d8cfc0)",
              background: "var(--sd-card, #fbf7f0)"
            }}
          >
            {/* Danger band above maxTorque */}
            <rect x="44" y="24" width="412" height={Math.max(4, wallY - 24)} fill="rgba(154, 74, 34, 0.12)" />
            <line x1="44" y1={wallY} x2="456" y2={wallY} stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.8" strokeDasharray="5 4" />
            <text x="454" y={wallY - 5} textAnchor="end" fontSize="9.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
              {maxTorque} N HARD STOP WALL
            </text>

            {/* Axes */}
            <line x1="44" y1="24" x2="44" y2="148" stroke="var(--sd-line, #d8cfc0)" strokeWidth="1.2" />
            <line x1="44" y1="148" x2="456" y2="148" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.2" />
            <text x="38" y="32" textAnchor="end" fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">210</text>
            <text x="38" y="92" textAnchor="end" fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">105</text>
            <text x="38" y="150" textAnchor="end" fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">0 N</text>

            {/* Old baseline trace (dashed) */}
            <polyline points={toWavePoints(waveOld)} fill="none" stroke="var(--sd-muted, #5a5047)" strokeWidth="1.6" strokeDasharray="4 3" />

            {/* New candidate trace (solid) */}
            <polyline points={toWavePoints(waveNew)} fill="none" stroke={torqueBreach ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />

            {/* Peak dot */}
            <circle
              cx={44 + (4 / 11) * 412}
              cy={148 - (Math.min(210, waveNew[4]) / 210) * 116}
              r="5"
              fill={torqueBreach ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink, #2b2622)"}
            />
            <text x="44" y="166" fontSize="9.5" fill="var(--sd-muted, #5a5047)" fontFamily="var(--sd-mono)">
              0.0 s (start) · Peak at 0.36 s: {waveNew[4]} N · Dashed = old version · Solid = new update
            </text>
          </svg>

          <div className="sfs-slider-row">
            <label htmlFor="rs-tq">
              J2 Peak Joint Force: <strong>{torque} N</strong> (Wall: {maxTorque} N)
            </label>
            <input id="rs-tq" type="range" min={40} max={210} value={torque} onChange={(e) => onChangeState({ torque: Number(e.target.value), speed, estopMs })} />
          </div>
          <div className="sfs-slider-row">
            <label htmlFor="rs-sp">
              Tool Center Speed: <strong>{speed} mm/s</strong> (Limit: 250 mm/s)
            </label>
            <input id="rs-sp" type="range" min={60} max={340} value={speed} onChange={(e) => onChangeState({ torque, speed: Number(e.target.value), estopMs })} />
          </div>
          <div className="sfs-slider-row">
            <label htmlFor="rs-es">
              E-Stop Reaction Time: <strong>{estopMs} ms</strong> (Limit: 50 ms)
            </label>
            <input id="rs-es" type="range" min={6} max={90} value={estopMs} onChange={(e) => onChangeState({ torque, speed, estopMs: Number(e.target.value) })} />
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
            <Button variant="primary" onClick={() => runPreset("Custom Lever Sweep", torque, speed, estopMs, lightCurtainTripped)}>
              Seal Current Run →
            </Button>
          </div>
        </Card>
      </div>

      {/* 3. TWO PURE-UNIT SIGNAL-DESK-UI BULLET CHARTS */}
      <div className="sfs-grid-2">
        <Card title="6-Joint Force Envelope (Newtons)" kicker={`Hard Stop Wall: ${maxTorque} N`}>
          <Bullet
            title={`All 6 Joints vs. ${maxTorque} N Wall`}
            unit="N"
            rows={joints.map((j) => ({ label: j.id + " " + j.name.split(" ")[1], value: j.currN, target: maxTorque, targetStatus: "agreed", unit: "N" }))}
            bands={[Math.max(80, maxTorque - 30), maxTorque]}
            bandNames={["Safe envelope", "Caution margin", "Hard stop"]}
            max={220}
            better="lower"
          />
        </Card>
        <Card title="Emergency Stop Reaction Time (Milliseconds)" kicker="Safety Limit: 50 ms">
          <Bullet
            title="Stopping Subsystem Reaction vs. 50 ms Limit"
            unit="ms"
            rows={[
              { label: "E-Stop Relay", value: estopMs, target: 50, targetStatus: "agreed", unit: "ms" },
              { label: "Light Curtain", value: lightCurtainTripped ? 62 : 11, target: 50, targetStatus: "agreed", unit: "ms" },
              { label: "Brake Engage", value: 19, target: 50, targetStatus: "agreed", unit: "ms" }
            ]}
            bands={[30, 50]}
            bandNames={["Fast response", "Watch band", "Timeout fault"]}
            max={90}
            better="lower"
          />
        </Card>
      </div>

      {/* 4. LIVE PRE-FLASH SAFETY CHECKLIST (UPDATES AS YOU TRIP FAULTS) */}
      <Card title="Live Pre-Flash Safety Checklist" kicker="Every safety gate must show a solid ink check before update can ship">
        <CheckGrid
          title={`${cell.name} live release readiness`}
          columns={["Computer check", "Logged", "Floor verified"]}
          rows={[
            { label: `All 6 joints <= ${maxTorque} N human-contact wall`, marks: [torqueBreach ? "notChecked" : "checked", "checked", "checked"] },
            { label: "Tool tip speed <= 250 mm/s collaborative cap", marks: [speedBreach ? "notChecked" : "checked", "checked", "checked"] },
            { label: "Emergency-stop relay <= 50 ms stop time", marks: [estopMs > 50 ? "notChecked" : "checked", "checked", "checked"] },
            { label: "Light curtain optical beam uninterrupted", marks: [lightCurtainTripped ? "notChecked" : "checked", "checked", "checked"] }
          ]}
          note="Any open dashed circle above keeps the Two-Person Release Certificate locked until the fault is resolved."
        />
      </Card>

      {/* 5. FIRMWARE VERSION DIFF TABLE */}
      <Card title={`Firmware Telemetry Diff · ${cell.firmware}`} kicker="Exactly What Changed Before Update">
        <Table
          caption="Joint-by-joint firmware force delta"
          rowKey={(r) => r.id}
          columns={[
            { key: "name", header: "Joint", primary: true },
            { key: "prev", header: "Previous", tone: "number", align: "end" },
            { key: "curr", header: "Candidate", tone: "number", align: "end" },
            { key: "delta", header: "Change", tone: "number", align: "end" },
            { key: "gate", header: "Gate Status", tone: "label" }
          ]}
          rows={joints.map((j) => {
            const d = j.currN - j.prevN;
            return {
              id: j.id,
              name: j.name,
              prev: `${j.prevN} N`,
              curr: `${j.currN} N`,
              delta: `${d >= 0 ? "+" : ""}${d} N`,
              gate: j.currN > maxTorque ? "STOPPED · OVER WALL" : "SAFE"
            };
          })}
        />
      </Card>
    </div>
  );
}
