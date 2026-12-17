import React, { useEffect } from "react";
import { Button, StatusTag } from "@mehtama1234/signal-desk-ui";
import type { VerticalId } from "../data/startups";

interface Props {
  step: number | null; // 0..3 when open, null when closed
  onStep: (next: number | null) => void;
  onNavigate: (id: VerticalId) => void;
}

interface TourStep {
  label: string;
  title: string;
  body: string;
  targetVertical: VerticalId;
  scrollText: string;
}

const STEPS: TourStep[] = [
  {
    label: "STEP 1 OF 4 · THE PLATFORM",
    title: "One shared engine underneath, five products on top",
    body: "Every SignalForge product shares the same 46 zero-dependency modules. Click any box in the system cutaway to jump straight into its workbench.",
    targetVertical: "showcase",
    scrollText: "One shared engine underneath, five products on top"
  },
  {
    label: "STEP 2 OF 4 · TEST A FAILURE",
    title: "Break a safety limit on purpose",
    body: "We opened RoboSafe for you. Try pushing wrist force past 150 N or clicking a joint — watch the computer block release immediately.",
    targetVertical: "robosafe",
    scrollText: "Interactive Safety Instrument"
  },
  {
    label: "STEP 3 OF 4 · TAMPER-PROOF LOGBOOK",
    title: "Try quietly editing an old record",
    body: "Click 'Try editing an old record' in the Locked Logbook. Changing even 1 digit in Record #1 breaks every seal after it in double rust.",
    targetVertical: "robosafe",
    scrollText: "Live Locked Logbook"
  },
  {
    label: "STEP 4 OF 4 · TWO-PERSON SIGN-OFF",
    title: "Two different specialists stamp release",
    body: "The computer checks the math, but two real named people must stamp both circles before the printable auditor PDF unlocks. Try stamping both with the same email — it blocks self-approval.",
    targetVertical: "robosafe",
    scrollText: "You're authorizing release on exactly this run"
  }
];

export function GuidedTourBar({ step, onStep, onNavigate }: Props) {
  useEffect(() => {
    if (step === null) return;
    const current = STEPS[step];
    if (!current) return;
    onNavigate(current.targetVertical);
    const timer = window.setTimeout(() => {
      const els = Array.from(document.querySelectorAll("h2, h3, summary, button"));
      const match = els.find((el) => el.textContent && el.textContent.includes(current.scrollText));
      if (match) match.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 120);
    return () => window.clearTimeout(timer);
  }, [step]);

  if (step === null) return null;
  const current = STEPS[step];

  return (
    <aside
      role="region"
      aria-label="Guided 4-step walkthrough"
      style={{
        position: "fixed",
        right: 20,
        bottom: 20,
        zIndex: 95,
        width: "min(410px, calc(100vw - 32px))",
        background: "var(--sd-card, #fbf7f0)",
        color: "var(--sd-ink, #2b2622)",
        border: "2px solid var(--sd-rust, #9a4a22)",
        borderRadius: 6,
        padding: "16px 18px",
        boxShadow: "0 16px 42px rgba(0,0,0,0.28)"
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <StatusTag kind="public">{current.label}</StatusTag>
        <button
          type="button"
          onClick={() => onStep(null)}
          aria-label="Close guided tour"
          style={{
            border: "none",
            background: "transparent",
            color: "var(--sd-muted, #5a5047)",
            fontSize: 12.5,
            fontWeight: 600,
            cursor: "pointer"
          }}
        >
          End tour ✕
        </button>
      </div>

      <h3 style={{ margin: "0 0 6px", fontFamily: "var(--sd-serif)", fontSize: 18, lineHeight: 1.25 }}>
        {current.title}
      </h3>
      <p style={{ margin: "0 0 14px", fontSize: 13.5, lineHeight: 1.5, color: "var(--sd-muted, #5a5047)" }}>
        {current.body}
      </p>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <Button size="sm" variant="secondary" disabled={step === 0} onClick={() => onStep(Math.max(0, step - 1))}>
          ← Back
        </Button>

        <div style={{ display: "flex", gap: 5 }}>
          {STEPS.map((s, i) => (
            <span
              key={s.label}
              style={{
                width: i === step ? 18 : 7,
                height: 7,
                borderRadius: 99,
                background: i === step ? "var(--sd-rust, #9a4a22)" : "var(--sd-line, #d8cfc0)"
              }}
            />
          ))}
        </div>

        {step < STEPS.length - 1 ? (
          <Button size="sm" variant="primary" onClick={() => onStep(step + 1)}>
            Next step →
          </Button>
        ) : (
          <Button size="sm" variant="primary" onClick={() => onStep(null)}>
            Finish tour ✓
          </Button>
        )}
      </div>
    </aside>
  );
}
