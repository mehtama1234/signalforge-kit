"""66th Suite — Server-Side Four-Eyes Approval Endpoints on SaaSApp & Live GitHub Pages Interactive Previews.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge import SaaSApp, SignalForgeClient


def main() -> int:
    # 1. Live server-side Four-Eyes Approval Certificate workflow on SaaSApp
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = SaaSApp(slug="approval-e2e", name="Approval E2E Desk", version="1.6.0")
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            cli = SignalForgeClient(f"http://127.0.0.1:{port}")
            cli.register("founder@approval.example.com", "ApprovePass!2026")

            req = cli.call(
                "POST",
                "/api/approvals/request",
                {"action_type": "release_signoff", "target_resource": "robosafe-v2", "requester": "pipeline@approval.example.com", "required_approvers": 2},
            )
            assert req["ok"] is True
            req_id = req["request"]["request_id"]

            # Self-approval attempt by requester MUST fail closed with HTTP 403!
            self_blocked = False
            try:
                cli.call("POST", "/api/approvals/vote", {"request_id": req_id, "approver": "pipeline@approval.example.com", "decision": "approve", "role": "SAFETY"})
            except RuntimeError as exc:
                assert "HTTP 403" in str(exc) and "self_approval_forbidden" in str(exc)
                self_blocked = True
            assert self_blocked

            # Specialist 1 votes -> still pending (1/2)
            v1 = cli.call("POST", "/api/approvals/vote", {"request_id": req_id, "approver": "signer@approval.example.com", "decision": "approve", "role": "SAFETY ENGINEER"})
            assert v1["ok"] is True and v1["request"]["status"] == "pending"

            # Specialist 2 votes -> transitions to approved + mints certificate_sha256!
            v2 = cli.call("POST", "/api/approvals/vote", {"request_id": req_id, "approver": "approver@approval.example.com", "decision": "approve", "role": "PLANT LEAD"})
            assert v2["ok"] is True and v2["request"]["status"] == "approved" and len(v2["request"]["certificate_sha256"]) == 64

            # Download branded %PDF-1.4 Four-Eyes Approval Certificate!
            pdf = cli.download_bytes(f"/api/approvals/{req_id}/certificate.pdf")
            assert pdf.startswith(b"%PDF-1.4") and len(pdf) > 400
        finally:
            srv.shutdown()
            srv.server_close()

    # 2. If running in signalforge-kit, verify all 5 live interactive GitHub Pages previews exist!
    prev_dir = ROOT / "docs" / "previews"
    previews_checked = 0
    if prev_dir.is_dir():
        for slug in ("robosafe-gate", "finaudit-desk", "iot-telemetry-qc", "medreg-check", "biotrial-vault"):
            for fn in ("index.html", "landing.html", "whitepaper.html", "deck.html"):
                p = prev_dir / slug / fn
                assert p.is_file() and p.stat().st_size > 2000, f"Missing live preview: {p}"
            previews_checked += 1

    cert = hashlib.sha256(json.dumps({"server_approvals": True, "previews": previews_checked}, sort_keys=True).encode()).hexdigest()
    print(f"[PASS] 66th Suite: Server-Side Four-Eyes Approval PDF Certificates (403 Self-Approval Blocked) + {previews_checked} Live GitHub Pages Previews verified! Cert: {cert[:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
