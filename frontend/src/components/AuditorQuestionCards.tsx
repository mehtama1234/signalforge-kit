import React from "react";
import { Button, Card } from "@mehtama1234/signal-desk-ui";
import type { VerticalId } from "../data/startups";

interface Props {
  onJump: (id: VerticalId) => void;
}

interface QuestionItem {
  num: number;
  kicker: string;
  question: string;
  answer: string;
  jumpId: Exclude<VerticalId, "showcase">;
  jumpLabel: string;
  visual: "fingerprint" | "tamper" | "twoeyes" | "privacy";
}

const QUESTIONS: QuestionItem[] = [
  {
    num: 1,
    kicker: "PROOF OF EXACT FILE",
    question: "“How do I know this PDF came from the exact file you tested?”",
    answer: "Every uploaded CSV gets a unique SHA-256 fingerprint printed right on the PDF certificate. Change one number in the file and the fingerprint changes completely.",
    jumpId: "robosafe",
    jumpLabel: "Inspect seal in RoboSafe →",
    visual: "fingerprint"
  },
  {
    num: 2,
    kicker: "PROOF AGAINST BACKDATING",
    question: "“Could someone quietly edit last month's failed check?”",
    answer: "No. Each new logbook entry locks in the fingerprint of the entry before it. Changing even one digit in an old record breaks every link after it.",
    jumpId: "finaudit",
    jumpLabel: "Test tamper check in FinAudit →",
    visual: "tamper"
  },
  {
    num: 3,
    kicker: "PROOF OF REAL OVERSIGHT",
    question: "“Did one person approve their own release?”",
    answer: "Impossible. The release button stays locked until two different named specialists stamp their own circles — entering the same email twice triggers a hard block.",
    jumpId: "medreg",
    jumpLabel: "Try 2-person stamps in MedReg →",
    visual: "twoeyes"
  },
  {
    num: 4,
    kicker: "PROOF OF PATIENT PRIVACY",
    question: "“Did real patient names or birthdays ever hit your server?”",
    answer: "Never. BioTrial scrubs names, dates of birth, emails, and IDs locally inside your browser first, and a second server check blocks any raw file accidentally dropped.",
    jumpId: "biotrial",
    jumpLabel: "Test live scrubber in BioTrial →",
    visual: "privacy"
  }
];

function MiniProofSvg({ kind }: { kind: QuestionItem["visual"] }) {
  return (
    <svg
      viewBox="0 0 280 68"
      width="100%"
      aria-hidden="true"
      style={{
        display: "block",
        borderRadius: 4,
        background: "var(--sd-sand, #ece4d5)",
        border: "1px solid var(--sd-line, #d8cfc0)",
        marginBottom: 10
      }}
    >
      {kind === "fingerprint" && (
        <g>
          <rect x="16" y="16" width="66" height="36" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.3" />
          <text x="49" y="38" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
            data.csv
          </text>
          <line x1="82" y1="34" x2="112" y2="34" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.8" />
          <polygon points="114,34 107,30 107,38" fill="var(--sd-rust, #9a4a22)" />
          <rect x="116" y="16" width="76" height="36" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.5" />
          <text x="154" y="38" textAnchor="middle" fontSize="10" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-mono)">
            a9f4…7e21
          </text>
          <line x1="192" y1="34" x2="212" y2="34" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.6" />
          <rect x="214" y="16" width="50" height="36" rx="3" fill="var(--sd-ink, #2b2622)" />
          <text x="239" y="38" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="var(--sd-card, #fbf7f0)" fontFamily="var(--sd-sans)">
            PDF
          </text>
        </g>
      )}
      {kind === "tamper" && (
        <g>
          {[18, 108, 198].map((x, i) => (
            <g key={x}>
              {i > 0 && (
                <>
                  <line x1={x - 24} y1="34" x2={x - 4} y2="34" stroke="var(--sd-rust, #9a4a22)" strokeWidth="1.8" strokeDasharray="3 3" />
                  <text x={x - 14} y="27" textAnchor="middle" fontSize="11" fontWeight="700" fill="var(--sd-rust, #9a4a22)">
                    ✕
                  </text>
                </>
              )}
              <rect
                x={x}
                y="17"
                width="64"
                height="34"
                rx="3"
                fill="var(--sd-card, #fbf7f0)"
                stroke="var(--sd-rust, #9a4a22)"
                strokeWidth="1.5"
                strokeDasharray={i > 0 ? "4 2" : undefined}
              />
              <text x={x + 32} y="38" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-sans)">
                {i === 0 ? "EDITED" : "BROKEN"}
              </text>
            </g>
          ))}
        </g>
      )}
      {kind === "twoeyes" && (
        <g>
          <circle cx="64" cy="34" r="22" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
          <text x="64" y="37" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
            SIGNER 1
          </text>
          <text x="140" y="38" textAnchor="middle" fontSize="14" fontWeight="700" fill="var(--sd-rust, #9a4a22)" fontFamily="var(--sd-sans)">
            ≠
          </text>
          <circle cx="216" cy="34" r="22" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.8" />
          <text x="216" y="37" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
            SIGNER 2
          </text>
        </g>
      )}
      {kind === "privacy" && (
        <g>
          <rect x="16" y="16" width="76" height="36" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.3" />
          <text x="54" y="38" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-sans)">
            Name · DOB
          </text>
          <line x1="92" y1="34" x2="118" y2="34" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.5" />
          <rect x="118" y="12" width="44" height="44" rx="3" fill="var(--sd-rust, #9a4a22)" />
          <text x="140" y="32" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#fbf7f0" fontFamily="var(--sd-sans)">
            0 BYTES
          </text>
          <text x="140" y="44" textAnchor="middle" fontSize="8" fill="#fbf7f0" fontFamily="var(--sd-sans)">
            WALL
          </text>
          <line x1="162" y1="34" x2="188" y2="34" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.5" strokeDasharray="3 2" />
          <rect x="188" y="16" width="76" height="36" rx="3" fill="var(--sd-card, #fbf7f0)" stroke="var(--sd-ink, #2b2622)" strokeWidth="1.3" strokeDasharray="4 2" />
          <text x="226" y="38" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="var(--sd-ink, #2b2622)" fontFamily="var(--sd-mono)">
            SUBJ-0419
          </text>
        </g>
      )}
    </svg>
  );
}

export function AuditorQuestionCards({ onJump }: Props) {
  return (
    <div className="sfs-grid-2">
      {QUESTIONS.map((q) => (
        <Card key={q.num} number={q.num} kicker={q.kicker} title={q.question}>
          <MiniProofSvg kind={q.visual} />
          <p style={{ margin: "0 0 12px", fontSize: 13.5, lineHeight: 1.55, color: "var(--sd-muted, #5a5047)" }}>
            {q.answer}
          </p>
          <div>
            <Button size="sm" variant="secondary" onClick={() => onJump(q.jumpId)}>
              {q.jumpLabel}
            </Button>
          </div>
        </Card>
      ))}
    </div>
  );
}
