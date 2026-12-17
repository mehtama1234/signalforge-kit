import React, { useMemo, useState } from "react";
import { Button, Card, StatusTag, Table } from "@mehtama1234/signal-desk-ui";
import { Bullet, HeatGrid } from "@mehtama1234/signal-desk-ui/charts";

export type IotScenario = "drifting" | "quarantined" | "cold_excursion" | "rolled_back";

export interface IotTelemetryProps {
  quarantined: boolean;
  onChangeState: (healthy: boolean, summary: string, failedRows: number, csvText: string) => void;
}

interface SensorNode {
  id: string;
  place: string;
  software: string;
  tempC: number;
  offByC: number;
  battery: string;
  status: "OK" | "TOO HOT" | "PAUSED";
  note: string;
  x: number;
}

export function IotTelemetryExperience({ quarantined, onChangeState }: IotTelemetryProps) {
  const [scenario, setScenario] = useState<IotScenario>(quarantined ? "quarantined" : "drifting");
  const [selectedId, setSelectedId] = useState<string>("Sensor 2");

  const nodes: SensorNode[] = useMemo(() => {
    const n2Temp = scenario === "rolled_back" ? 22.3 : scenario === "cold_excursion" ? 28.4 : 27.2;
    const n2Sw = scenario === "rolled_back" ? "2.3.9" : "2.4.0";
    const n2Status: SensorNode["status"] =
      scenario === "quarantined" ? "PAUSED" : scenario === "rolled_back" ? "OK" : "TOO HOT";

    const n5Temp = scenario === "cold_excursion" ? 26.6 : 21.9;
    const n5Sw = scenario === "cold_excursion" ? "2.4.0" : "2.3.9";
    const n5Status: SensorNode["status"] = scenario === "cold_excursion" ? "TOO HOT" : "OK";

    return [
      { id: "Sensor 1", place: "North Room", software: "2.3.9", tempC: 22.4, offByC: 0.2, battery: "96%", status: "OK", note: "Reading steady. No missed check-ins.", x: 66 },
      {
        id: "Sensor 2",
        place: "South Room",
        software: n2Sw,
        tempC: n2Temp,
        offByC: Number(Math.abs(n2Temp - 22.2).toFixed(1)),
        battery: "91%",
        status: n2Status,
        note:
          n2Status === "PAUSED"
            ? "Paused so bad numbers do not ruin the daily report. Waiting for a technician to undo update 2.4."
            : n2Status === "TOO HOT"
              ? "Software update 2.4 makes this sensor read 5 degrees hotter than the room really is."
              : "Back on software 2.3.9. Reading matches the room thermometer again.",
        x: 146
      },
      { id: "Sensor 3", place: "East Shelf", software: "2.3.9", tempC: 22.1, offByC: 0.1, battery: "98%", status: "OK", note: "Reading steady. Checked against hand thermometer 2 weeks ago.", x: 226 },
      { id: "Sensor 4", place: "West Shelf", software: "2.3.9", tempC: 22.3, offByC: 0.1, battery: "94%", status: "OK", note: "Reading steady. Strong wireless signal.", x: 306 },
      {
        id: "Sensor 5",
        place: "Cold Room",
        software: n5Sw,
        tempC: n5Temp,
        offByC: Number(Math.abs(n5Temp - 22.2).toFixed(1)),
        battery: "88%",
        status: n5Status,
        note: n5Status === "TOO HOT" ? "Also running update 2.4. Reading 4.4 degrees too high." : "Reading steady inside the cold room.",
        x: 386
      },
      { id: "Sensor 6", place: "Loading Bay", software: "2.3.9", tempC: 22.5, offByC: 0.3, battery: "92%", status: "OK", note: "Reading steady near the bay door.", x: 454 }
    ];
  }, [scenario]);

  const activeNode = nodes.find((n) => n.id === selectedId) || nodes[1];
  const brokenNodes = nodes.filter((n) => n.status === "TOO HOT");
  const pausedNodes = nodes.filter((n) => n.status === "PAUSED");
  const allGood = brokenNodes.length === 0;

  const applyScenario = (next: IotScenario) => {
    setScenario(next);
    if (next === "quarantined") {
      onChangeState(
        true,
        "Paused Sensor 2 (update 2.4). The other 5 sensors are reading normally.",
        0,
        "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3.9\nNODE-03,22.1,2.3.9\nNODE-04,22.3,2.3.9\nNODE-05,21.9,2.3.9\nNODE-06,22.5,2.3.9"
      );
    } else if (next === "rolled_back") {
      onChangeState(
        true,
        "Undid update 2.4. All 6 sensors are back on 2.3.9 and reading normally.",
        0,
        "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3.9\nNODE-02,22.3,2.3.9\nNODE-03,22.1,2.3.9\nNODE-04,22.3,2.3.9\nNODE-05,21.9,2.3.9\nNODE-06,22.5,2.3.9"
      );
    } else if (next === "cold_excursion") {
      onChangeState(
        false,
        "Stopped: Sensor 2 (28.4 °C) and Sensor 5 (26.6 °C) on update 2.4 are both reading way too hot.",
        2,
        "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3.9\nNODE-02,28.4,2.4.0\nNODE-03,22.1,2.3.9\nNODE-05,26.6,2.4.0"
      );
    } else {
      onChangeState(
        false,
        "Stopped: Sensor 2 (update 2.4) reads 27.2 °C — 5 degrees hotter than the safe room limit.",
        1,
        "node_id,temp_c,fw_ver\nNODE-01,22.4,2.3.9\nNODE-02,27.2,2.4.0\nNODE-03,22.1,2.3.9\nNODE-04,22.3,2.3.9"
      );
    }
  };

  const yOf = (temp: number) => Math.max(20, Math.min(138, 152 - (temp - 18) * 10.5));

  const heatValues: Array<Array<number | null>> = useMemo(() => {
    return nodes.map((n) => {
      if (n.status === "PAUSED") return [0.3, 1.4, 3.8, 5.0, null, null];
      if (n.status === "TOO HOT") return [0.4, 1.2, 2.9, 4.1, n.offByC, n.offByC];
      return [0.1, 0.2, 0.2, 0.1, n.offByC, n.offByC];
    });
  }, [nodes]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* 1. FOUR PLAIN-WORD STEPS */}
      <Card title="Six room temperature sensors · Building East" kicker="Catch bad updates before they ruin your data">
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10, marginBottom: 14 }}>
          {[
            { step: "1. Readings in", state: "CHECKED", ok: true, detail: "6 sensors reporting" },
            {
              step: "2. Safe range",
              state: allGood ? "ALL IN RANGE" : "TOO HOT",
              ok: allGood,
              detail: allGood ? "0 sensors off" : `${brokenNodes.length} sensor(s) too high`
            },
            {
              step: "3. Update 2.4",
              state: scenario === "rolled_back" ? "UNDONE" : scenario === "quarantined" ? "PAUSED" : "NEEDS ACTION",
              ok: allGood,
              detail: pausedNodes.length ? `${pausedNodes.length} sensor paused` : scenario === "rolled_back" ? "All back on 2.3.9" : "Bad update running"
            },
            {
              step: "4. Daily report",
              state: allGood ? "READY TO SIGN" : "HELD BACK",
              ok: allGood,
              detail: allGood ? "Waiting on 2 people" : "Fix bad sensors first"
            }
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
          <Button variant="primary" onClick={() => applyScenario("quarantined")}>
            Pause bad sensors (update 2.4)
          </Button>
          <Button onClick={() => applyScenario("rolled_back")}>Undo update 2.4 (fix all 6)</Button>
          <Button onClick={() => applyScenario("drifting")}>Show Sensor 2 bug</Button>
          <Button onClick={() => applyScenario("cold_excursion")}>Test 2 broken sensors</Button>
        </div>
      </Card>

      {/* 2. CLICKABLE ROOM PICTURE + PLAIN INSPECTOR */}
      <div className="sfs-grid-2">
        <Card title="Which sensors are reading too hot?" kicker="Click any dot (1–6) to see why">
          <svg viewBox="0 0 500 176" width="100%" role="img" aria-label="Six temperature sensors compared to the safe room band of 19.7 to 24.7 degrees" style={{ display: "block", marginBottom: 12 }}>
            <rect x="2" y="2" width="496" height="172" rx="4" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rule, #dccfba)" strokeWidth="1.2" />
            <rect x="20" y={yOf(24.7)} width="460" height={yOf(19.7) - yOf(24.7)} fill="var(--sd-sand, #ece4d5)" />
            <line x1="20" y1={yOf(24.7)} x2="480" y2={yOf(24.7)} stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.5" strokeDasharray="5 4" />
            <line x1="20" y1={yOf(22.2)} x2="480" y2={yOf(22.2)} stroke="var(--sd-muted, #7d7268)" strokeWidth="1" strokeDasharray="2 3" />
            <line x1="20" y1={yOf(19.7)} x2="480" y2={yOf(19.7)} stroke="var(--sd-muted, #7d7268)" strokeWidth="1.2" strokeDasharray="5 4" />
            <text x="476" y={yOf(24.7) - 5} textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fontWeight="600" fill="var(--sd-rust, #9a4a22)">
              TOO HOT ABOVE 24.7 °C
            </text>
            <text x="476" y={yOf(19.7) + 12} textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fill="var(--sd-muted)">
              TOO COLD BELOW 19.7 °C
            </text>
            {nodes.map((n, idx) => {
              const cy = yOf(n.tempC);
              const isSel = n.id === selectedId;
              const isBad = n.status === "TOO HOT";
              const isPaused = n.status === "PAUSED";
              const fill = isBad ? "var(--sd-rust, #9a4a22)" : isPaused ? "var(--sd-card, #fbf7f0)" : "var(--sd-ink, #2b2622)";
              const stroke = isBad ? "var(--sd-rust, #9a4a22)" : isPaused ? "var(--sd-muted, #7d7268)" : "var(--sd-ink, #2b2622)";
              return (
                <g key={n.id} style={{ cursor: "pointer" }} onClick={() => setSelectedId(n.id)}>
                  {isSel && <circle cx={n.x} cy={cy} r="13" fill="none" stroke={stroke} strokeWidth="1.6" strokeDasharray="3 2" />}
                  <circle cx={n.x} cy={cy} r="8" fill={fill} stroke={stroke} strokeWidth="2" strokeDasharray={isPaused ? "2 2" : undefined} />
                  <text x={n.x} y={cy + 21} textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="9.5" fontWeight={isSel ? "700" : "500"} fill={isBad ? "var(--sd-rust, #9a4a22)" : "var(--sd-ink)"}>
                    S{idx + 1}
                  </text>
                </g>
              );
            })}
          </svg>

          <div style={{ padding: "12px 14px", borderRadius: 6, background: "var(--sd-sand, #ece4d5)", border: "1px solid var(--sd-rule)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <strong style={{ fontFamily: "var(--sd-serif)", fontSize: 16 }}>
                {activeNode.id} · {activeNode.place}
              </strong>
              <StatusTag kind={activeNode.status === "TOO HOT" ? "illustrative" : activeNode.status === "PAUSED" ? "reading" : "public"}>
                {activeNode.status}
              </StatusTag>
            </div>
            <p style={{ margin: "0 0 8px", fontSize: 13.5, color: "var(--sd-muted)" }}>{activeNode.note}</p>
            <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontFamily: "var(--sd-mono)", fontSize: 12 }}>
              <span>Reads: <strong>{activeNode.tempC.toFixed(1)} °C</strong></span>
              <span>Off by: <strong>{activeNode.offByC.toFixed(1)} °C</strong></span>
              <span>Software: <strong>{activeNode.software}</strong></span>
              <span>Battery: {activeNode.battery}</span>
            </div>
          </div>
        </Card>

        {/* How far off each sensor is (°C) */}
        <Card title="How far off each sensor is (°C)" kicker="Anything past 2.5 °C stops the report">
          <Bullet
            title="Degrees away from the 22.2 °C room target"
            unit="°C"
            rows={nodes.map((n) => ({
              label: `${n.id} (${n.software})`,
              value: n.status === "PAUSED" ? null : n.offByC,
              target: 2.5,
              targetStatus: "agreed",
              unit: "°C"
            }))}
            bands={[1.5, 2.5]}
            bandNames={["Spot on", "Getting warm", "Too far off"]}
            max={7}
            better="lower"
          />
        </Card>
      </div>

      {/* 3. TODAY'S READINGS OVER TIME (STRIPED = PAUSED) */}
      <Card title="How each sensor drifted through the day (°C off)" kicker="Striped boxes mean the sensor was paused">
        <HeatGrid
          title="Degrees away from room target every 4 hours"
          rows={nodes.map((n) => `${n.id} (${n.place})`)}
          columns={["12 AM", "4 AM", "8 AM", "12 PM", "4 PM", "8 PM"]}
          values={heatValues}
          unit="°C"
          unitSingular="°C"
          bands={[
            { below: 0.5, label: "Spot on (< 0.5 °C)" },
            { below: 1.5, label: "Slightly off (0.5–1.5 °C)" },
            { below: 2.5, label: "Close to limit (1.5–2.5 °C)" },
            { label: "Over limit (≥ 2.5 °C)" }
          ]}
          nullLabel="Paused"
          nullMeaning="sensor turned off so it cannot spoil the report"
        />
      </Card>

      {/* 4. SIMPLE SENSOR LIST */}
      <Card title="All 6 sensors at a glance" kicker="Current room reading and software">
        <Table
          caption="Room temperature sensors and software versions"
          rowKey={(r) => r.id}
          columns={[
            { key: "id", header: "Sensor", primary: true },
            { key: "place", header: "Room" },
            { key: "software", header: "Software", tone: "label" },
            { key: "temp", header: "Reads", tone: "number", align: "end" },
            { key: "offBy", header: "Off by", tone: "number", align: "end" },
            { key: "status", header: "Status", tone: "label" }
          ]}
          rows={nodes.map((n) => ({
            id: n.id,
            place: n.place,
            software: n.software,
            temp: `${n.tempC.toFixed(1)} °C`,
            offBy: `${n.offByC.toFixed(1)} °C`,
            status: n.status
          }))}
        />
      </Card>
    </div>
  );
}
