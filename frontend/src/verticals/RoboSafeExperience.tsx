import React, { useMemo, useState } from "react";
import { Button, Card, StatusTag, Table } from "@mehtama1234/signal-desk-ui";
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

export function RoboSafeExperience({
  torque,
  speed,
  estopMs,
  maxTorque,
  onChangeState,
  onSealRun
}: RoboSafeProps) {
  const [selectedJoint, setSelectedJoint] = useState<string>("J2");
  const [lightCurtainTripped, setLightCurtainTripped] = useState(false);

  const joints: JointInfo[] = useMemo(
    () => [
      { id: "J1", name: "J1 Base Turret", prevN: 92, currN: Math.round(torque * 0.82), speedDeg: 42, stopMm: 18, role: "Rotates the entire cell column; high inertia during fast slews.", cx: 76, cy: 162 },
      { id: "J2", name: "J2 Shoulder Lift", prevN: 118, currN: torque, speedDeg: Math.round(speed * 0.34), stopMm: Math.round(torque * 0.24), role: "Carries full arm + payload gravity load; primary human chest-contact hazard.", cx: 146, cy: 96 },
      { id: "J3", name: "J3 Elbow Pitch", prevN: 114, currN: Math.round(torque * 0.91), speedDeg: Math.round(speed * 0.42), stopMm: 26, role: "Extends reach into the collaborative operator hand-off zone.", cx: 248, cy: 76 },
      { id: "J4", name: "J4 Forearm Roll", prevN: 64, currN: Math.round(torque * 0.52), speedDeg: 85, stopMm: 11, role: "Orients the tool flange before part insertion.", cx: 318, cy: 96 },
      { id: "J5", name: "J5 Wrist Pitch", prevN: 58, currN: Math.round(torque * 0.48), speedDeg: 92, stopMm: 9, role: "Controls end-effector angle near operator hands.", cx: 368, cy: 112 },
      { id: "J6", name: "J6 Tool Flange", prevN: 44, currN: Math.round(torque * 0.36), speedDeg: 110, stopMm: 6, role: "Applies gripper clamping torque at the workpiece.", cx: 404, cy: 122 }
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
      ? `${label}: Peak ${tq} N <= ${maxTorque} N, ${sp} mm/s, E-stop ${es} ms — SAFE TO FLASH v2.5.0-rc3.`
      : `${label}: FIRMWARE BLOCKED (${tq > maxTorque ? `Torque ${tq} N > ${maxTorque} N` : ""}${sp > 250 ? ` · Speed ${sp} mm/s > 250` : ""}${es > 50 ? ` · E-stop ${es} ms > 50 ms` : ""}${curtain ? " · Light Curtain Open" : ""}).`;
    onSealRun(summary, passed, failed, csv);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. 4-STAGE FIRMWARE RELEASE GATE STATE MACHINE */}
      <Card title="Robot Cell B-04 · Software Update Check (v2.4 → v2.5)" kicker="Every safety check must pass before the robot can run the new update">
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10, marginBottom: 14 }}>
          {[
            { step: "1. Telemetry", state: "VERIFIED", ok: true, detail: "6 joints · 1000 Hz" },
            { step: "2. Force & Speed", state: torqueBreach || speedBreach ? "STOPPED" : "VERIFIED", ok: !(torqueBreach || speedBreach), detail: `${torque} N / ${speed} mm/s` },
            { step: "3. Stop Latency", state: estopBreach ? "STOPPED" : "VERIFIED", ok: !estopBreach, detail: lightCurtainTripped ? "Curtain Open" : `${estopMs} ms vs 50 ms` },
            { step: "4. OTA Flash", state: anyBreach ? "LOCKED" : "WAITING ON 2 SIGNERS", ok: !anyBreach, detail: anyBreach ? "Release halted" : "Ready for stamps" }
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
          <Button variant="primary" onClick={() => runPreset("Collaborative Pick", 118, 180, 14, false)}>
            Safe Pick (118 N)
          </Button>
          <Button onClick={() => runPreset("High-Speed Palletize", 144, 242, 22, false)}>
            Caution Margin (144 N)
          </Button>
          <Button onClick={() => runPreset("Collision Spike Fault", 184, 295, 14, false)}>
            Test Collision Spike (184 N)
          </Button>
          <Button onClick={() => runPreset("E-Stop Relay Lag", 112, 170, 68, false)}>
            Test E-Stop Lag (68 ms)
          </Button>
          <Button onClick={() => runPreset("Light Curtain Trip", 118, 180, 14, true)}>
            Trip Light Curtain
          </Button>
        </div>
      </Card>

      {/* 2. CLICKABLE 6-AXIS WORKCELL CUTAWAY + JOINT INSPECTOR */}
      <div className="sfs-grid-2">
        <Card title="Robot arm & worker zone · Click any joint (J1–J6)" kicker="See how close the arm gets to the 150 N wall">
          <svg viewBox="0 0 500 210" width="100%" role="img" aria-label="Interactive 6-axis robot workcell cutaway with human collaborative zone and 150 N stop wall" style={{ display: "block", marginBottom: 12 }}>
            <rect x="2" y="2" width="496" height="206" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
            {/* Human collaborative zone */}
            <rect x={wallX} y="14" width={484 - wallX} height="168" fill={anyBreach ? "rgba(154, 74, 34, 0.14)" : "var(--sd-sand, #ece4d5)"} />
            <line x1={wallX} y1="14" x2={wallX} y2="182" stroke="var(--sd-rust, #9a4a22)" strokeWidth="2" strokeDasharray="5 4" />
            <text x={wallX - 6} y="28" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="10" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
              {maxTorque} N HUMAN-CONTACT WALL
            </text>
            {/* Light curtain beam */}
            <line x1="468" y1="22" x2="468" y2="176" stroke={lightCurtainTripped ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted, #7d7268)"} strokeWidth={lightCurtainTripped ? "3" : "1.5"} strokeDasharray="3 4" />
            <text x="462" y="174" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill={lightCurtainTripped ? "var(--sd-rust, #9a4a22)" : "var(--sd-muted)"}>
              {lightCurtainTripped ? "LIGHT CURTAIN TRIPPED" : "LIGHT CURTAIN CLEAR"}
            </text>
            {/* Floor & pedestal */}
            <line x1="16" y1="182" x2="484" y2="182" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.4" />
            <rect x="44" y="156" width="64" height="26" rx="3" fill="var(--sd-ink, #2b2622)" />
            {/* 6-DOF Arm segments */}
            <polyline
              points={`76,162 146,96 248,76 318,96 368,112 ${tipX},122`}
              fill="none"
              stroke={strokeMain}
              strokeWidth="6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* Clickable joints J1..J6 */}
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

          {/* Direct-Click Joint Inspector Box */}
          <div style={{ padding: "12px 14px", borderRadius: 6, background: "var(--sd-sand, #ece4d5)", border: "1px solid var(--sd-rule)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <strong style={{ fontFamily: "var(--sd-serif)", fontSize: 16 }}>{activeJoint.name}</strong>
              <StatusTag kind={activeJoint.currN > maxTorque ? "illustrative" : "public"}>
                {activeJoint.currN > maxTorque ? `${activeJoint.currN} N · OVER WALL` : `${activeJoint.currN} N · SAFE`}
              </StatusTag>
            </div>
            <p style={{ margin: "0 0 8px", fontSize: 13.5, color: "var(--sd-muted)" }}>{activeJoint.role}</p>
            <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontFamily: "var(--sd-mono)", fontSize: 12 }}>
              <span>v2.4.1: {activeJoint.prevN} N</span>
              <span>v2.5.0-rc3: <strong>{activeJoint.currN} N</strong> ({activeJoint.currN - activeJoint.prevN >= 0 ? "+" : ""}{activeJoint.currN - activeJoint.prevN} N)</span>
              <span>Stopping distance: {activeJoint.stopMm} mm</span>
            </div>
          </div>
        </Card>

        {/* Manual Physical Levers */}
        <Card title="Test force, speed, and stop time yourself" kicker="Drag any slider to recompute all 6 joints">
          <div className="sfs-slider-row">
            <label htmlFor="rs-tq">
              J2 Peak Joint Torque: <strong>{torque} N</strong> (Wall: {maxTorque} N)
            </label>
            <input id="rs-tq" type="range" min={40} max={210} value={torque} onChange={(e) => onChangeState({ torque: Number(e.target.value), speed, estopMs })} />
          </div>
          <div className="sfs-slider-row">
            <label htmlFor="rs-sp">
              Tool Center Speed (TCP): <strong>{speed} mm/s</strong> (ISO Limit: 250 mm/s)
            </label>
            <input id="rs-sp" type="range" min={60} max={340} value={speed} onChange={(e) => onChangeState({ torque, speed: Number(e.target.value), estopMs })} />
          </div>
          <div className="sfs-slider-row">
            <label htmlFor="rs-es">
              E-Stop Relay Latency: <strong>{estopMs} ms</strong> (PL-d Limit: 50 ms)
            </label>
            <input id="rs-es" type="range" min={6} max={90} value={estopMs} onChange={(e) => onChangeState({ torque, speed, estopMs: Number(e.target.value) })} />
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
            <Button variant="primary" onClick={() => runPreset("Custom Lever Sweep", torque, speed, estopMs, lightCurtainTripped)}>
              Seal Current Envelope Run →
            </Button>
          </div>
        </Card>
      </div>

      {/* 3. TWO PURE-UNIT SIGNAL-DESK-UI BULLET CHARTS (ONE SCALE PER CHART) */}
      <div className="sfs-grid-2">
        <Card title="6-Joint Torque Envelope (Newtons)" kicker={`Hard Stop Wall: ${maxTorque} N`}>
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
        <Card title="Safety-Rated Stop Latency (Milliseconds)" kicker="ISO 13849 PL-d Limit: 50 ms">
          <Bullet
            title="Stopping Subsystem Latency vs. 50 ms Limit"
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

      {/* 4. FIRMWARE VERSION DIFF TABLE (v2.4.1-prod vs v2.5.0-rc3) */}
      <Card title="Firmware Telemetry Diff · v2.4.1-prod vs. v2.5.0-rc3" kicker="Exactly What Changed Before OTA Flash">
        <Table
          caption="Joint-by-joint firmware torque delta"
          rowKey={(r) => r.id}
          columns={[
            { key: "name", header: "Joint", primary: true },
            { key: "prev", header: "v2.4.1-prod", tone: "number", align: "end" },
            { key: "curr", header: "v2.5.0-rc3", tone: "number", align: "end" },
            { key: "delta", header: "Delta", tone: "number", align: "end" },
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
