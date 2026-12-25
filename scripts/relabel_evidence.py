"""Put every visible evidence note on the house labels. Repeatable.

    python scripts/relabel_evidence.py            update sources, example pages and the built studio app
    python scripts/relabel_evidence.py --check    change nothing; exit 1 if anything is out of date

House labels: Measured, Simulated, Planning estimate, Assumed, Not known; Illustrative only for a drawing that
shows no numbers. This site wrote "Modeled" or "Illustrative" next to figures that do show numbers:
  * a figure worked out by our savings model                    -> Planning estimate
  * a number we chose as a starting input (the 600-hour baseline,
    the example batch mix, the example cost of one failure)      -> Assumed
"Illustrative placement" (a split line you drag, no numbers) stays Illustrative.
The internal style keys (status "illustrative", StatusTag kind) are not visible text and are left as they are.
The same text sits in the generators (signalforge/gtm.py, roi_proposal.py, ui/*.html), the frontend source, the
generated example pages (examples/, docs/previews/) and the built studio app (docs/studio-app/), which cannot be
rebuilt here without the UI package, so all are changed together. Numbers and claims are not touched.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".html", ".py", ".tsx", ".ts", ".js", ".md"}
SKIP = ("docs/kit/", "scripts/relabel_evidence.py")

PHRASES = [
    ("Modeled baseline, not a guarantee.", "Planning estimate, not a guarantee."),
    ("Modeled example, not a guarantee.", "Planning estimate, not a guarantee."),
    ("Modeled baseline (not a guarantee)", "Planning estimate (not a guarantee)"),
    ("Modeled 12-Mo Savings", "12-Mo Savings · Planning estimate"),
    ("Modeled Yr-1 Hours Saved", "Yr-1 Hours Saved · Planning estimate"),
    ("MODELED CASE READY", "PLANNING ESTIMATE READY"),
    ("MODELED ROI:", "ROI (PLANNING ESTIMATE):"),
    ("Modeled baseline: ", "Assumed baseline: "),
    ("Modeled engineering", "Planning estimate: engineering"),
    ("Illustrative model assuming", "Planning estimate, assuming"),
    ("Illustrative batch mix", "Assumed batch mix"),
    ("Illustrative cost of a single failure", "Assumed cost of a single failure"),
    ("Estimate from your sliders", "Planning estimate from your sliders"),
    ("(modeled baseline)", "(Planning estimate)"),
]


def files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f and Path(f).suffix in SUFFIXES and not f.startswith(SKIP)]


def relabel(text: str) -> str:
    for old, new in PHRASES:
        text = text.replace(old, new)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for rel in files():
        p = ROOT / rel
        try:
            old = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        new = relabel(old)
        if new != old:
            stale.append(rel)
            if not a.check:
                p.write_text(new, encoding="utf-8", newline="")
    if a.check:
        if stale:
            print("[FAIL] old evidence notes remain; run scripts/relabel_evidence.py:", *stale, sep="\n  ")
            return 1
        print("[OK] every evidence note uses the house labels")
    else:
        print(f"updated {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
