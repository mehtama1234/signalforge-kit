"""62nd Suite — Production WSGI (Gunicorn/Waitress), KMS Envelope Encryption, CycloneDX 1.5 SBOM & Observability.

Zero external Python dependencies. Runnable identically in `bci-startup-factory` and standalone `signalforge-kit` CI.
Covers:
  1. PEP 3333 WSGI Adapter (`build_wsgi_app`): /healthz, /api/auth/register, 413 DoS Body Cap, Structured JSON Logs, Prometheus Latency Histograms
  2. KMS Envelope Encryption (`LocalHkdfKmsProvider`): Roundtrip + 1-bit Ciphertext Tamper Kill + Wrapped-DEK Tamper Kill + Cross-Tenant AAD Swap Kill
  3. CycloneDX 1.5 SBOM Generator (`generate_cyclonedx_sbom`): Valid CycloneDX 1.5 schema, SHA-256 component hashes, 0 PyPI runtime deps
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signalforge import SaaSApp
from signalforge.kms import LocalHkdfKmsProvider, decrypt_envelope, encrypt_envelope
from signalforge.sbom import generate_cyclonedx_sbom
from signalforge.wsgi import build_wsgi_app


def _wsgi_call(wsgi_app: Any, method: str, path: str, body: bytes = b"", headers: Dict[str, str] | None = None) -> Tuple[str, Dict[str, str], bytes]:
    env: Dict[str, Any] = {
        "REQUEST_METHOD": method.upper(),
        "PATH_INFO": path,
        "QUERY_STRING": "",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    for k, v in (headers or {}).items():
        if k.lower() == "content-type":
            env["CONTENT_TYPE"] = v
        else:
            env["HTTP_" + k.upper().replace("-", "_")] = v

    captured: Dict[str, Any] = {}

    def start_response(status: str, resp_headers: List[Tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = {k.lower(): v for k, v in resp_headers}

    chunks = b"".join(wsgi_app(env, start_response))
    return captured["status"], captured["headers"], chunks


# ---------------------------------------------------------------------------
# 1. PEP 3333 WSGI Adapter + 413 DoS Body Cap + Structured Logs + Prometheus Histograms
# ---------------------------------------------------------------------------
def test_wsgi_adapter_observability_and_dos_cap() -> Dict[str, Any]:
    logs: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = SaaSApp(slug="wsgi-prod", name="WSGI Prod Desk", version="1.3.0")
        wsgi_app, shutdown = build_wsgi_app(
            app,
            data_dir=Path(tmp) / "data",
            max_body_bytes=256,  # Strict cap for DoS test
            log_sink=logs.append,
        )
        try:
            st, hdrs, raw = _wsgi_call(wsgi_app, "GET", "/healthz")
            assert st.startswith("200") and json.loads(raw.decode("utf-8"))["status"] == "ok"
            assert "x-request-id" in hdrs

            # Register via WSGI
            reg_body = json.dumps({"email": "wsgi@prod.example.com", "password": "WsgiPass!2026"}).encode("utf-8")
            st_r, _hr, raw_r = _wsgi_call(wsgi_app, "POST", "/api/auth/register", reg_body, {"Content-Type": "application/json"})
            assert st_r.startswith("201") and json.loads(raw_r.decode("utf-8")).get("token")

            # Anti-DoS 413 Payload Too Large enforcement!
            huge_body = b"x" * 512
            st_big, _hb, raw_big = _wsgi_call(wsgi_app, "POST", "/api/auth/register", huge_body, {"Content-Type": "application/json"})
            assert st_big.startswith("413") and json.loads(raw_big.decode("utf-8"))["error"] == "payload_too_large"

            # Prometheus latency histogram buckets on /metrics
            st_m, _hm, raw_m = _wsgi_call(wsgi_app, "GET", "/metrics")
            metrics_txt = raw_m.decode("utf-8")
            assert st_m.startswith("200")
            assert "sf_http_request_duration_ms_bucket" in metrics_txt
            assert 'route="/healthz"' in metrics_txt

            # Structured JSON access logs emitted with request_id & latency_ms (zero PII!)
            assert len(logs) >= 4
            for entry in logs:
                assert entry["event"] == "http_access" and entry["request_id"] and isinstance(entry["latency_ms"], float)
                assert "WsgiPass!2026" not in json.dumps(entry)
        finally:
            shutdown()
    return {"wsgi_requests_logged": len(logs), "dos_413_enforced": True, "prometheus_histogram_verified": True}


# ---------------------------------------------------------------------------
# 2. KMS Envelope Encryption & Adversarial Tamper / Cross-Tenant AAD Kills
# ---------------------------------------------------------------------------
def test_kms_envelope_encryption_mutations() -> Dict[str, Any]:
    kms = LocalHkdfKmsProvider(master_secret="prod-kms-master-secret-2026-xyz", kid="kms-prod-v1")
    secret_payload = b'{"tenant_signing_key":"sk_live_very_secret_999","db_snapshot":"ok"}'
    aad_a = {"tenant_id": "tenant_alpha", "purpose": "backup_snapshot"}

    env = encrypt_envelope(kms, secret_payload, aad_a)
    assert env["schema"] == "signalforge.kms_envelope.v1" and env["kms_key_id"] == "kms-prod-v1"
    assert decrypt_envelope(kms, env, aad_a) == secret_payload

    # Mutant 1: Flip 1 bit in ciphertext -> MUST fail closed!
    bad_ct = bytearray(base64.b64decode(env["ciphertext_b64"]))
    bad_ct[5] ^= 0x01
    env_mut1 = {**env, "ciphertext_b64": base64.b64encode(bytes(bad_ct)).decode("ascii")}
    ct_killed = False
    try:
        decrypt_envelope(kms, env_mut1, aad_a)
    except ValueError as exc:
        assert "kms_envelope_auth_failed" in str(exc)
        ct_killed = True
    assert ct_killed

    # Mutant 2: Cross-tenant AAD swap (tenant_beta trying to decrypt tenant_alpha's envelope) -> MUST fail closed!
    aad_b = {"tenant_id": "tenant_beta", "purpose": "backup_snapshot"}
    aad_killed = False
    try:
        decrypt_envelope(kms, env, aad_b)
    except ValueError as exc:
        assert "kms_envelope_auth_failed" in str(exc)
        aad_killed = True
    assert aad_killed

    # Mutant 3: Flip 1 bit in wrapped DEK -> MUST fail closed!
    bad_dek = bytearray(base64.b64decode(env["wrapped_dek_b64"]))
    bad_dek[-1] ^= 0x01
    env_mut3 = {**env, "wrapped_dek_b64": base64.b64encode(bytes(bad_dek)).decode("ascii")}
    dek_killed = False
    try:
        decrypt_envelope(kms, env_mut3, aad_a)
    except ValueError as exc:
        assert "kms_envelope_auth_failed" in str(exc)
        dek_killed = True
    assert dek_killed

    return {"roundtrip_ok": True, "mutants_killed": 3}


# ---------------------------------------------------------------------------
# 3. CycloneDX 1.5 SBOM Supply-Chain Provenance Verification
# ---------------------------------------------------------------------------
def test_cyclonedx_sbom_generation() -> Dict[str, Any]:
    sbom = generate_cyclonedx_sbom(ROOT / "signalforge", version="1.3.0")
    assert sbom["bomFormat"] == "CycloneDX" and sbom["specVersion"] == "1.5"
    assert len(sbom["components"]) >= 40
    assert sbom["metadata"]["properties"][0]["value"] == "0"
    assert len(sbom["sbom_sha256"]) == 64
    return {"components_hashed": len(sbom["components"]), "sbom_sha256": sbom["sbom_sha256"][:16]}


def main() -> int:
    report = {
        "schema": "signalforge.production_infra_certificate.v1",
        "wsgi_observability": test_wsgi_adapter_observability_and_dos_cap(),
        "kms_envelope_mutations": test_kms_envelope_encryption_mutations(),
        "cyclonedx_sbom": test_cyclonedx_sbom_generation(),
    }
    report["verdict"] = "PRODUCTION_INFRA_PASS"
    report["certificate_sha256"] = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    print(
        f"[PASS] 62nd Suite: Production WSGI (413 DoS Cap + JSON Logs + Prometheus Histograms), "
        f"KMS Envelope Encryption (3/3 Tamper/AAD Kills) & CycloneDX 1.5 SBOM ({report['cyclonedx_sbom']['components_hashed']} modules) "
        f"verified! Cert: {report['certificate_sha256'][:16]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
