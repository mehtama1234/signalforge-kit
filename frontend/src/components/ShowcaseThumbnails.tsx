import React from "react";
import type { StartupConfig } from "../data/startups";

const CARD = "var(--sd-card, #fbf7f0)";
const SAND = "var(--sd-sand, #ece4d5)";
const RULE = "var(--sd-rule, #dccfba)";
const INK = "var(--sd-ink, #2b2622)";
const MUTED = "var(--sd-muted, #5a5047)";
const RUST = "var(--sd-rust, #9a4a22)";

export function StartupThumbnail({ id }: { id: StartupConfig["id"] }) {
  if (id === "robosafe") {
    return (
      <svg viewBox="0 0 280 86" width="100%" aria-hidden="true" style={{ display: "block", marginBottom: 10 }}>
        <rect x="1" y="1" width="278" height="84" rx="4" fill={SAND} stroke={RULE} />
        <rect x="196" y="8" width="76" height="70" fill="rgba(154, 74, 34, 0.14)" />
        <line x1="196" y1="8" x2="196" y2="78" stroke={RUST} strokeWidth="1.6" strokeDasharray="4 3" />
        <rect x="24" y="60" width="32" height="14" rx="2" fill={INK} />
        <polyline points="40,60 88,28 158,36 226,46" fill="none" stroke={RUST} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="88" cy="28" r="4.5" fill={CARD} stroke={RUST} strokeWidth="1.8" />
        <circle cx="158" cy="36" r="4.5" fill={CARD} stroke={RUST} strokeWidth="1.8" />
        <circle cx="226" cy="46" r="5" fill={RUST} />
        <text x="190" y="20" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="600" fill={RUST}>
          150 N WALL
        </text>
      </svg>
    );
  }
  if (id === "finaudit") {
    return (
      <svg viewBox="0 0 280 86" width="100%" aria-hidden="true" style={{ display: "block", marginBottom: 10 }}>
        <rect x="1" y="1" width="278" height="84" rx="4" fill={SAND} stroke={RULE} />
        <rect x="14" y="14" width="104" height="58" rx="3" fill={CARD} stroke={INK} strokeWidth="1.1" />
        <rect x="162" y="14" width="104" height="58" rx="3" fill={CARD} stroke={INK} strokeWidth="1.1" />
        <line x1="24" y1="28" x2="106" y2="28" stroke={INK} strokeWidth="2.4" />
        <line x1="172" y1="28" x2="254" y2="28" stroke={INK} strokeWidth="2.4" />
        <line x1="24" y1="44" x2="106" y2="44" stroke={RUST} strokeWidth="2.8" />
        <line x1="172" y1="44" x2="242" y2="44" stroke={RUST} strokeWidth="2.8" strokeDasharray="3 2" />
        <line x1="24" y1="58" x2="90" y2="58" stroke={MUTED} strokeWidth="2" />
        <line x1="172" y1="58" x2="238" y2="58" stroke={MUTED} strokeWidth="2" />
        <text x="140" y="47" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="9" fontWeight="700" fill={RUST}>
          -$0.01
        </text>
      </svg>
    );
  }
  if (id === "iot") {
    return (
      <svg viewBox="0 0 280 86" width="100%" aria-hidden="true" style={{ display: "block", marginBottom: 10 }}>
        <rect x="1" y="1" width="278" height="84" rx="4" fill={SAND} stroke={RULE} />
        <rect x="14" y="34" width="252" height="32" fill={CARD} />
        <line x1="14" y1="34" x2="266" y2="34" stroke={RUST} strokeWidth="1.4" strokeDasharray="4 3" />
        <line x1="14" y1="66" x2="266" y2="66" stroke={MUTED} strokeWidth="1.1" strokeDasharray="4 3" />
        <circle cx="42" cy="50" r="5" fill={INK} />
        <circle cx="88" cy="20" r="6" fill={RUST} />
        <circle cx="134" cy="52" r="5" fill={INK} />
        <circle cx="180" cy="48" r="5" fill={INK} />
        <circle cx="226" cy="51" r="5" fill={INK} />
        <text x="102" y="23" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="600" fill={RUST}>
          +5 °C DRIFT
        </text>
      </svg>
    );
  }
  if (id === "medreg") {
    return (
      <svg viewBox="0 0 280 86" width="100%" aria-hidden="true" style={{ display: "block", marginBottom: 10 }}>
        <rect x="1" y="1" width="278" height="84" rx="4" fill={SAND} stroke={RULE} />
        <line x1="14" y1="28" x2="266" y2="28" stroke={RUST} strokeWidth="1.4" strokeDasharray="4 3" />
        <polyline points="16,66 56,62 96,56 128,46 154,18 186,44 224,58 264,56" fill="none" stroke={RUST} strokeWidth="2.4" />
        <circle cx="154" cy="18" r="4.5" fill={RUST} />
        <text x="262" y="22" textAnchor="end" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="600" fill={RUST}>
          41.0 °C LIMIT
        </text>
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 280 86" width="100%" aria-hidden="true" style={{ display: "block", marginBottom: 10 }}>
      <rect x="1" y="1" width="278" height="84" rx="4" fill={SAND} stroke={RULE} />
      <rect x="16" y="22" width="68" height="42" rx="4" fill={CARD} stroke={INK} strokeWidth="1.2" />
      <text x="50" y="46" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="600" fill={INK}>
        LAPTOP
      </text>
      <line x1="84" y1="43" x2="106" y2="43" stroke={INK} strokeWidth="1.4" />
      <rect x="106" y="22" width="68" height="42" rx="4" fill="rgba(154, 74, 34, 0.14)" stroke={RUST} strokeWidth="1.8" />
      <text x="140" y="46" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="700" fill={RUST}>
        0 NAMES
      </text>
      <line x1="174" y1="43" x2="196" y2="43" stroke={INK} strokeWidth="1.4" />
      <rect x="196" y="22" width="68" height="42" rx="4" fill={CARD} stroke={INK} strokeWidth="1.2" strokeDasharray="3 2" />
      <text x="230" y="46" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="8.5" fontWeight="600" fill={INK}>
        VAULT
      </text>
    </svg>
  );
}
