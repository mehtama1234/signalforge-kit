"""Bring the Signal Desk UI onto the house kit (docs/kit). Repeatable; run it after any export.

    python3 scripts/move_to_kit.py            update signal-desk.css and every inline copy of it
    python3 scripts/move_to_kit.py --check    change nothing; exit 1 if a file is out of date

Every page here styles itself with signalforge/ui/signal-desk.css: linked as /ui/signal-desk.css when served,
and copied inline into the static previews under docs/previews/. This script edits the stylesheet and each copy
the same way:
  1. The --sf-* colour and font tokens in the light :root block and the [data-theme="dark"] block take the
     kit's values, read from docs/kit/tokens.css (so a newer kit flows through on the next run).
  2. A phone-fit block is added once: grid columns may shrink, wide tables scroll inside their box,
     form controls stay inside their card. It changes no colour, size or text.
Spacing, layout and every other rule are left as they are.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT_TOKENS = ROOT / "docs" / "kit" / "tokens.css"
SIGNATURE = "/* SignalForge Kit — Signal Desk Editorial UI System"

# --sf-* name -> kit name with the same meaning
COLOURS = {
    "--sf-bg": "--page", "--sf-paper": "--page", "--sf-surface": "--paper", "--sf-surface-2": "--sand",
    "--sf-ink": "--ink", "--sf-muted": "--muted", "--sf-accent": "--rust", "--sf-accent-deep": "--rust-dark",
    "--sf-espresso": "--espresso", "--sf-peach": "--peach", "--sf-danger": "--hold", "--sf-danger-soft": "--hold-wash",
    "--sf-border": "--line", "--sf-hatch-line": "--line-strong",
}
FONTS = {"--sf-serif": "--font-display", "--sf-read": "--font-body", "--sf-sans": "--font-label"}

PHONE_MARK = "/* phone fit (scripts/move_to_kit.py) */"
PHONE_FIT = PHONE_MARK + """
@media (max-width: 640px) {
  .sf-grid { grid-template-columns: minmax(0, 1fr); }
  .sf-grid > *, .sf-card { min-width: 0; }
  .sf-input { max-width: 100%; }
  table.sf-table { display: block; max-width: 100%; overflow-x: auto; }
}
"""


def parse_block(css: str, selector: str) -> dict[str, str]:
    i = css.index(selector + "{") + len(selector) + 1
    out = {}
    for decl in css[i:css.index("}", i)].split(";"):
        if decl.strip().startswith("--") and ":" in decl:
            k, v = decl.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def kit_values() -> tuple[dict[str, str], dict[str, str]]:
    css = KIT_TOKENS.read_text(encoding="utf-8")
    light = parse_block(css, ":root")
    dark = dict(light)
    dark.update(parse_block(css, ':root[data-theme="dark"]'))
    return light, dark


def set_tokens(block: str, vals: dict[str, str], with_fonts: bool) -> str:
    want = {k: vals[v] for k, v in COLOURS.items()}
    if with_fonts:
        want.update({k: vals[v] for k, v in FONTS.items()})
    for name, value in want.items():
        block = re.sub(rf"({re.escape(name)}:\s*)[^;]+;", lambda m: m.group(1) + value + ";", block, count=1)
    return block


def bring(text: str) -> str:
    light, dark = kit_values()
    start = text.index(SIGNATURE)
    root_open = text.index(":root {", start)
    root_close = text.index("}", root_open)
    text = text[:root_open] + set_tokens(text[root_open:root_close], light, True) + text[root_close:]
    dark_open = text.index('[data-theme="dark"] {', start)
    dark_close = text.index("}", dark_open)
    text = text[:dark_open] + set_tokens(text[dark_open:dark_close], dark, False) + text[dark_close:]
    if PHONE_MARK not in text:
        anchor = "@media (prefers-reduced-motion: reduce)"
        i = text.index(anchor, start)
        text = text[:i] + PHONE_FIT + text[i:]
    return text


def targets() -> list[Path]:
    files = subprocess.check_output(["git", "ls-files", "*.css", "*.html"], cwd=ROOT, text=True).split()
    out = []
    for f in files:
        if f.startswith(("docs/kit/", "frontend/node_modules/")):
            continue
        p = ROOT / f
        if SIGNATURE in p.read_text(encoding="utf-8", errors="ignore"):
            out.append(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    files = targets()
    for p in files:
        t = p.read_text(encoding="utf-8")
        n = bring(t)
        if n != t:
            stale.append(p.relative_to(ROOT).as_posix())
            if not a.check:
                p.write_text(n, encoding="utf-8")
    print(f"Signal Desk stylesheet and inline copies found: {len(files)}")
    if a.check:
        if stale:
            print(f"[FAIL] {len(stale)} file(s) out of date, run scripts/move_to_kit.py:")
            for s in stale:
                print("  ", s)
            return 1
        print("[OK] every copy uses the kit's values")
    else:
        print(f"updated {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
