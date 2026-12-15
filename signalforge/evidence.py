"""signalforge.evidence — Pure-Python PDF 1.4 Generator, SHA-256 Signed ZIP Dossier & CSV/JSON Validators."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import textwrap
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Sequence, Tuple


def _pdf_escape(text: str) -> str:
    clean = text.encode("latin-1", "replace").decode("latin-1")
    return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def parse_csv_rows(csv_text: str) -> List[Dict[str, str]]:
    """Parse CSV text into normalized lowercase-key row dicts."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    rows: List[Dict[str, str]] = []
    for r in reader:
        if not r:
            continue
        rows.append({str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()})
    return rows


def build_branded_pdf(
    title: str,
    subtitle: str,
    verdict: str,
    receipt_sha256: str,
    kpi_rows: Sequence[Tuple[str, str]],
    findings: Sequence[str],
    charter_note: str,
) -> bytes:
    """Build a valid single-page PDF 1.4 report with Signal Desk archival styling (zero external dependencies)."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    cmds: List[str] = [
        "0.953 0.929 0.886 rg 0 0 612 792 re f",
        "0.604 0.290 0.133 rg 0 742 612 50 re f",
        "BT /F2 15 Tf 0.984 0.969 0.941 rg 42 762 Td (" + _pdf_escape(title) + ") Tj ET",
        "BT /F1 9 Tf 0.953 0.929 0.886 rg 42 748 Td (" + _pdf_escape(subtitle + "  |  " + ts) + ") Tj ET",
        "0.984 0.969 0.941 rg 42 686 528 42 re f",
        "0.847 0.812 0.753 RG 1 w 42 686 528 42 re S",
        "BT /F2 11 Tf 0.604 0.290 0.133 rg 54 710 Td (VERDICT: " + _pdf_escape(verdict) + ") Tj ET",
        "BT /F1 8.5 Tf 0.35 0.29 0.25 rg 54 694 Td (SHA-256 Receipt: " + _pdf_escape(receipt_sha256) + ") Tj ET",
        "BT /F2 11 Tf 0.169 0.149 0.133 rg 42 664 Td (Key Verification Metrics) Tj ET",
        "0.847 0.812 0.753 RG 0.8 w 42 658 m 570 658 l S",
    ]
    y = 640
    for k, v in kpi_rows[:12]:
        cmds.append(f"BT /F2 9.5 Tf 0.169 0.149 0.133 rg 48 {y} Td (" + _pdf_escape(f"{k}:") + ") Tj ET")
        cmds.append(f"BT /F1 9.5 Tf 0.35 0.29 0.25 rg 235 {y} Td (" + _pdf_escape(str(v)[:62]) + ") Tj ET")
        y -= 18

    y -= 10
    cmds.append(f"BT /F2 11 Tf 0.169 0.149 0.133 rg 42 {y} Td (Audit Findings & Gates) Tj ET")
    y -= 6
    cmds.append(f"0.847 0.812 0.753 RG 0.8 w 42 {y} m 570 {y} l S")
    y -= 16
    for item in findings[:14]:
        for ln in textwrap.wrap(f"- {item}", width=88)[:2]:
            if y < 105:
                break
            cmds.append(f"BT /F1 9 Tf 0.169 0.149 0.133 rg 48 {y} Td (" + _pdf_escape(ln) + ") Tj ET")
            y -= 14

    cmds.append("0.949 0.894 0.878 rg 42 42 528 52 re f")
    cmds.append("0.486 0.176 0.137 RG 1.2 w 42 42 528 52 re S")
    cmds.append("BT /F2 8.5 Tf 0.486 0.176 0.137 rg 52 80 Td (TRUTH-IN-EVIDENCE CHARTER) Tj ET")
    cy = 67
    for ln in textwrap.wrap(charter_note, width=96)[:2]:
        cmds.append(f"BT /F1 8 Tf 0.169 0.149 0.133 rg 52 {cy} Td (" + _pdf_escape(ln) + ") Tj ET")
        cy -= 11

    stream = "\n".join(cmds).encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return buf.getvalue()


def build_signed_dossier_zip(
    product_slug: str,
    title: str,
    verdict: str,
    receipt_sha256: str,
    audit_payload: Dict[str, Any],
    pdf_bytes: bytes,
    charter_note: str,
) -> bytes:
    """Package report.pdf, audit_result.json, EXECUTIVE_SUMMARY.md, and MANIFEST_SHA256.json into a signed ZIP."""
    audit_bytes = json.dumps(audit_payload, indent=2, sort_keys=True).encode("utf-8")
    md_bytes = (
        f"# {title}\n\n"
        f"- **Product**: `{product_slug}`\n"
        f"- **Verdict**: `{verdict}`\n"
        f"- **Source Run Receipt SHA-256**: `{receipt_sha256}`\n\n"
        f"> **Truth-in-Evidence Charter**: {charter_note}\n"
    ).encode("utf-8")
    files = {"report.pdf": pdf_bytes, "audit_result.json": audit_bytes, "EXECUTIVE_SUMMARY.md": md_bytes}
    manifest = {
        "schema": "signalforge.signed_dossier_manifest.v1",
        "product": product_slug,
        "verdict": verdict,
        "source_receipt_sha256": receipt_sha256,
        "files_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
        zf.writestr("MANIFEST_SHA256.json", json.dumps(manifest, indent=2).encode("utf-8"))
    return out.getvalue()
