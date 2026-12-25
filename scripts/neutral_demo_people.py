"""Replace demo people with roles, and put every demo address on example.com. Repeatable.

    python scripts/neutral_demo_people.py            update sources, example pages, tests and the built studio app
    python scripts/neutral_demo_people.py --check    change nothing; exit 1 if anything is out of date

* Made-up patients become role names: Jane Doe -> Test Patient, Robert Chen -> Sample Patient,
  Maria Silva -> Demo Patient (the privacy demo counts rows, not name shapes, so it still works).
* Addresses that carry a person's name become roles: the default signer is signer@example.com.
* Every other demo address keeps its local part and moves under example.com, which is reserved for examples
  (RFC 2606). Its old domain becomes a sub-domain, so separate demo tenants and actors stay separate:
  dev@biotrial-vault.io -> dev@biotrial-vault.example.com.
CSV files are not edited here (the repository's review rules keep CSV files out of pull requests).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".html", ".py", ".tsx", ".ts", ".js", ".mjs", ".md", ".json", ".txt", ".yml", ".yaml", ".toml"}
SKIP = ("docs/kit/", "scripts/neutral_demo_people.py", "package-lock.json", "frontend/package-lock.json")

NAMES = {"Jane Doe": "Test Patient", "Robert Chen": "Sample Patient", "Maria Silva": "Demo Patient"}
PEOPLE = {
    "maya.patel@company.io": "signer@example.com",
    "alex.kim@company.io": "reviewer@example.com",
    "jane.doe@clinic.org": "test.patient@example.com",
    "jane.doe@hospital.org": "test.patient@example.com",
    "rchen@mail.com": "sample.patient@example.com",
    "msilva@clinic.org": "demo.patient@example.com",
    "alice.chen@clinic.org": "site.coordinator@example.com",
    "jane@med.io": "patient@example.com",
    "alice@corp.io": "founder@corp.example.com",
    "david@approval.io": "approver@approval.example.com",
    "maya@approval.io": "signer@approval.example.com",
    "you@company.io": "you@example.com",
    "name@company.io": "name@example.com",
}
EMAIL = re.compile(r"\b([A-Za-z0-9._%+-]+)@((?:[a-z0-9-]+\.)*?[a-z0-9-]+)\.(com|io|org|dev|ai)\b")
KEEP_DOMAINS = {"example", "anthropic"}


def move(m: re.Match[str]) -> str:
    whole = m.group(0)
    if whole in PEOPLE:
        return PEOPLE[whole]
    local, dom, tld = m.groups()
    if dom in KEEP_DOMAINS or dom.endswith(".example") or dom.split(".")[-1] == "example":
        return whole
    return f"{local}@{dom.replace('.', '-')}.example.com"


def neutral(text: str) -> str:
    for old, new in NAMES.items():
        text = text.replace(old, new)
    for old, new in PEOPLE.items():
        text = text.replace(old, new)
    return EMAIL.sub(move, text)


def files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f and Path(f).suffix in SUFFIXES and not f.startswith(SKIP) and not f.endswith(SKIP)]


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
        new = neutral(old)
        if new != old:
            stale.append(rel)
            if not a.check:
                p.write_text(new, encoding="utf-8", newline="")
    if a.check:
        if stale:
            print("[FAIL] demo people or addresses remain; run scripts/neutral_demo_people.py:", *stale, sep="\n  ")
            return 1
        print("[OK] demo people are roles and demo addresses are on example.com")
    else:
        print(f"updated {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
