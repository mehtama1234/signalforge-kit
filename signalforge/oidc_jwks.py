"""signalforge.oidc_jwks — Zero-Dependency Pure-Python OIDC RS256 JWKS Verifier (Okta / Entra ID / Google Workspace).

Verifies RFC 7519 RS256 (RSASSA-PKCS1-v1_5 SHA-256) JWT signatures against standard JWKS (`kty=RSA`, `n`, `e`, `kid`)
using Python's built-in arbitrary-precision modular exponentiation (`pow(sig, e, n)`) and RFC 3447 DigestInfo checking.
Zero external PyPI dependencies.
"""
from __future__ import annotations

import base64
import hashlib
import json
import time
import urllib.request
from typing import Any, Dict, Optional

# RFC 3447 / RFC 8017 SHA-256 ASN.1 DigestInfo prefix
_SHA256_DIGEST_INFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def _b64url_decode(txt: str) -> bytes:
    pad = "=" * ((4 - len(txt) % 4) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def fetch_jwks(jwks_url: str, timeout: float = 10.0) -> Dict[str, Any]:
    """Fetch a remote OIDC JWKS JSON document over HTTPS."""
    req = urllib.request.Request(jwks_url, headers={"Accept": "application/json", "User-Agent": "SignalForge-OIDC/1.4"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def verify_rs256_signature(signing_input: bytes, signature: bytes, n_b64: str, e_b64: str) -> bool:
    """Verify an RSASSA-PKCS1-v1_5 SHA-256 signature using pure-Python modular exponentiation."""
    n_bytes = _b64url_decode(n_b64)
    e_bytes = _b64url_decode(e_b64)
    n = int.from_bytes(n_bytes, "big")
    e = int.from_bytes(e_bytes, "big")
    k = len(n_bytes)
    if len(signature) != k or n <= 0 or e <= 0:
        return False

    s_int = int.from_bytes(signature, "big")
    if s_int >= n:
        return False

    m_int = pow(s_int, e, n)
    em = m_int.to_bytes(k, "big")

    digest = hashlib.sha256(signing_input).digest()
    t = _SHA256_DIGEST_INFO_PREFIX + digest
    ps_len = k - len(t) - 3
    if ps_len < 8:
        return False
    expected_em = b"\x00\x01" + (b"\xff" * ps_len) + b"\x00" + t
    # Constant-time length-matched comparison
    if len(em) != len(expected_em):
        return False
    diff = 0
    for a, b in zip(em, expected_em):
        diff |= a ^ b
    return diff == 0


def verify_rs256_jwt_with_jwks(
    token: str,
    jwks: Dict[str, Any],
    expected_issuer: str = "",
    expected_audience: str = "",
    now_ts: Optional[float] = None,
    leeway_seconds: int = 30,
) -> Dict[str, Any]:
    """Verify an OIDC RS256 JWT against a JWKS dictionary (fail-closed on alg, kid, signature, exp, iss, aud)."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("oidc_jwt_malformed")
    h_b64, p_b64, s_b64 = parts
    header = json.loads(_b64url_decode(h_b64).decode("utf-8"))
    if header.get("alg") != "RS256":
        raise ValueError(f"oidc_unsupported_alg: {header.get('alg')}")

    kid = str(header.get("kid") or "")
    keys = jwks.get("keys") or []
    matched = None
    for k in keys:
        if k.get("kty") == "RSA" and (not kid or str(k.get("kid") or "") == kid):
            matched = k
            break
    if matched is None:
        raise ValueError(f"oidc_jwks_kid_not_found: {kid}")

    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig_bytes = _b64url_decode(s_b64)
    if not verify_rs256_signature(signing_input, sig_bytes, str(matched["n"]), str(matched["e"])):
        raise ValueError("oidc_rs256_signature_invalid")

    claims = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    now = time.time() if now_ts is None else float(now_ts)
    exp = claims.get("exp")
    if exp is None or float(exp) + leeway_seconds < now:
        raise ValueError("oidc_jwt_expired")

    if expected_issuer and str(claims.get("iss") or "") != expected_issuer:
        raise ValueError("oidc_issuer_mismatch")

    if expected_audience:
        aud = claims.get("aud")
        aud_list = aud if isinstance(aud, list) else [aud]
        if expected_audience not in aud_list:
            raise ValueError("oidc_audience_mismatch")

    return {"ok": True, "alg": "RS256", "kid": kid, "claims": claims}
