import React, { useEffect, useMemo, useRef, useState } from "react";
import { StatusTag } from "@mehtama1234/signal-desk-ui";

export interface PaletteAction {
  id: string;
  group: string;
  title: string;
  subtitle: string;
  shortcut?: string;
  run: () => void;
}

interface Props {
  open: boolean;
  onClose: () => void;
  actions: PaletteAction[];
}

export function CommandPaletteModal({ open, onClose, actions }: Props) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return actions;
    return actions.filter(
      (a) =>
        a.title.toLowerCase().includes(q) ||
        a.subtitle.toLowerCase().includes(q) ||
        a.group.toLowerCase().includes(q)
    );
  }, [actions, query]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setSelected(0);
      window.setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  useEffect(() => {
    setSelected(0);
  }, [query]);

  if (!open) return null;

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") {
      e.preventDefault();
      onClose();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      setSelected((s) => Math.min(filtered.length - 1, s + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSelected((s) => Math.max(0, s - 1));
    } else if (e.key === "Enter" && filtered[selected]) {
      e.preventDefault();
      filtered[selected].run();
      onClose();
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Quick Jump Command Palette"
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(25, 22, 19, 0.62)",
        display: "flex",
        alignItems: "flex-start",
        justifyContent: "center",
        padding: "80px 16px 16px",
        zIndex: 130
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        onKeyDown={onKeyDown}
        style={{
          width: "100%",
          maxWidth: 620,
          background: "var(--sd-card, #fbf7f0)",
          color: "var(--sd-ink, #2b2622)",
          border: "1.5px solid var(--sd-rust, #9a4a22)",
          borderRadius: 6,
          boxShadow: "0 20px 56px rgba(0,0,0,0.34)",
          overflow: "hidden"
        }}
      >
        {/* Search Input */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 16px", borderBottom: "1px solid var(--sd-line, #d8cfc0)" }}>
          <StatusTag kind="public">JUMP</StatusTag>
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to any page, product workbench, CLI builder, RLS test, or deck…"
            aria-label="Search pages and actions"
            style={{
              flex: 1,
              border: 0,
              outline: "none",
              background: "transparent",
              color: "var(--sd-ink, #2b2622)",
              fontSize: 15,
              fontFamily: "var(--sd-sans)"
            }}
          />
          <span style={{ fontSize: 11.5, fontFamily: "var(--sd-mono)", color: "var(--sd-muted, #5a5047)" }}>Esc</span>
        </div>

        {/* Results */}
        <div style={{ maxHeight: 380, overflowY: "auto", padding: 8 }}>
          {filtered.length === 0 ? (
            <div style={{ padding: "24px 16px", textAlign: "center", fontSize: 13.5, color: "var(--sd-muted, #5a5047)" }}>
              No matching pages or tools for “{query}”.
            </div>
          ) : (
            filtered.map((item, idx) => {
              const isSel = idx === selected;
              return (
                <button
                  key={item.id}
                  type="button"
                  onMouseEnter={() => setSelected(idx)}
                  onClick={() => {
                    item.run();
                    onClose();
                  }}
                  style={{
                    width: "100%",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 12,
                    padding: "10px 12px",
                    borderRadius: 4,
                    border: isSel ? "1px solid var(--sd-rust, #9a4a22)" : "1px solid transparent",
                    background: isSel ? "var(--sd-sand, #ece4d5)" : "transparent",
                    color: "var(--sd-ink, #2b2622)",
                    textAlign: "left",
                    cursor: "pointer"
                  }}
                >
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 700, fontFamily: "var(--sd-serif)" }}>{item.title}</div>
                    <div style={{ fontSize: 12, color: "var(--sd-muted, #5a5047)" }}>
                      {item.group} · {item.subtitle}
                    </div>
                  </div>
                  {item.shortcut && (
                    <span style={{ fontFamily: "var(--sd-mono)", fontSize: 11, padding: "2px 6px", borderRadius: 3, border: "1px solid var(--sd-line, #d8cfc0)", color: "var(--sd-muted, #5a5047)" }}>
                      {item.shortcut}
                    </span>
                  )}
                </button>
              );
            })
          )}
        </div>

        {/* Footer Hints */}
        <div style={{ display: "flex", justifyContent: "space-between", padding: "8px 16px", borderTop: "1px solid var(--sd-line, #d8cfc0)", fontSize: 11.5, color: "var(--sd-muted, #5a5047)", background: "var(--sd-sand, #ece4d5)" }}>
          <span>↑ / ↓ to move · Enter to open</span>
          <span>11 pages · 5 live benches · 10-slide deck</span>
        </div>
      </div>
    </div>
  );
}
