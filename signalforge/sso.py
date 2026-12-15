"""signalforge.sso — Zero-Dependency Enterprise SSO (OIDC/IdP Signed Assertion Verifier & JIT Tenant Provisioning)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, Optional


def _b64u_enc(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_dec(txt: str) -> bytes:
    pad = "=" * ((4 - len(txt) % 4) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def issue_sso_assertion(
    email: str,
    idp_issuer: str = "https://sso.enterprise.okta.com",
    tenant_id: Optional[str] = None,
    role: str = "clinician",
    sso_secret: Optional[str] = None,
    ttl_seconds: int = 300,
) -> str:
    """Create a signed enterprise IdP OIDC-style assertion token (for Okta/Entra/Google Workspace integration & testing)."""
    secret = (sso_secret or os.environ.get("SIGNALFORGE_SSO_SECRET") or "sf_sso_idp_shared_secret_2026").encode("utf-8")
    now = int(time.time())
    clean_email = email.strip().lower()
    domain = clean_email.split("@")[-1] if "@" in clean_email else "enterprise.local"
    tid = tenant_id or f"sso_{domain.replace('.', '_')}"
    header = _b64u_enc(json.dumps({"alg": "HS256", "typ": "SSO-ASSERTION"}, separators=(",", ":")).encode("utf-8"))
    payload = _b64u_enc(
        json.dumps(
            {"iss": idp_issuer, "email": clean_email, "tenant_id": tid, "role": role, "iat": now, "exp": now + int(ttl_seconds)},
            separators=(",", ":"),
        ).encode("utf-8")
    )
    sig = _b64u_enc(hmac.new(secret, f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_sso_assertion(assertion: str, sso_secret: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Verify signed enterprise IdP SSO assertion and return normalized claims."""
    try:
        secret = (sso_secret or os.environ.get("SIGNALFORGE_SSO_SECRET") or "sf_sso_idp_shared_secret_2026").encode("utf-8")
        parts = assertion.strip().split(".")
        if len(parts) != 3:
            return None
        h_b64, p_b64, sig_b64 = parts
        expected = _b64u_enc(hmac.new(secret, f"{h_b64}.{p_b64}".encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(sig_b64, expected):
            return None
        claims = json.loads(_b64u_dec(p_b64).decode("utf-8"))
        if int(claims.get("exp", 0)) < int(time.time()):
            return None
        if "@" not in str(claims.get("email", "")):
            return None
        return claims
    except Exception:
        return None
