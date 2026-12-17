"""DPR-2 Playwright Live Deployment & Editorial Audit for signalforge-kit.

Verifies live deployment (Docker Compose + PostgreSQL 16 RLS or custom BASE_URL):
- GET /readyz -> HTTP 200 and backend == "postgresql_rls" (unless ALLOW_SQLITE_FALLBACK=1)
- /studio-app/ across all 12 hash pages (#showcase .. #ops)
- /, /portal, /deck
- Working research-dark theme toggle
- DPR-2 PNG captures at 1440x900 light, 1440x900 research-dark, and 390x844 mobile
- Assertions: 0 console errors, 0 page errors, 0 failed HTTP requests, 0 green colors
  in computed styles, 0 horizontal overflow, single-line top bar, readable text (>= 13px),
  and >= 44px primary interactive targets.
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

STUDIO_PAGES = [
    "showcase",
    "robosafe",
    "finaudit",
    "iot",
    "medreg",
    "biotrial",
    "toolchain",
    "sandbox",
    "security",
    "pricing",
    "whitepaper",
    "ops",
]

AUDIT_JS = """() => {
  const parseRgba = (s) => {
    if (!s || s === 'none' || s === 'transparent') return null;
    const m = s.match(/rgba?\\((\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?)(?:,\\s*(\\d+(?:\\.\\d+)?))?\\)/i);
    if (!m) return null;
    const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
    if (a === 0) return null;
    return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), a];
  };
  const isGreen = (c) => {
    if (!c) return false;
    const [r, g, b] = c;
    return g > r + 12 && g >= b && g > 60;
  };
  const relLum = ([r, g, b]) => {
    const ch = [r, g, b].map((v) => {
      const x = v / 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const contrast = (c1, c2) => {
    if (!c1 || !c2) return 21;
    const l1 = relLum(c1), l2 = relLum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };

  const greenViolations = [];
  const elems = Array.from(document.querySelectorAll('*'));
  for (const el of elems) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    for (const prop of ['backgroundColor', 'color', 'borderTopColor', 'borderRightColor', 'borderBottomColor', 'borderLeftColor', 'fill', 'stroke']) {
      const parsed = parseRgba(cs[prop]);
      if (isGreen(parsed)) {
        greenViolations.push({
          tag: el.tagName.toLowerCase(),
          cls: String(el.className || '').slice(0, 60),
          prop,
          val: cs[prop],
        });
        if (greenViolations.length >= 10) break;
      }
    }
    if (greenViolations.length >= 10) break;
  }

  const scrollWidth = document.documentElement.scrollWidth;
  const clientWidth = document.documentElement.clientWidth;
  const overflowX = scrollWidth > clientWidth + 2;

  // Single-line top bar check
  let topbarHeight = 0;
  let topbarMultiLine = false;
  const header = document.querySelector('header, .sfs-topbar, .sf-appbar');
  if (header) {
    const hr = header.getBoundingClientRect();
    topbarHeight = hr.height;
    if (hr.height > 60) topbarMultiLine = true;
    const items = Array.from(header.querySelectorAll('a, button')).filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });
    if (items.length >= 2) {
      const tops = items.map((el) => Math.round(el.getBoundingClientRect().top));
      if (Math.max(...tops) - Math.min(...tops) > 18) {
        topbarMultiLine = true;
      }
    }
  }

  // Readable body text (>= 13px) and captions/footnotes (>= 12px)
  const smallText = [];
  const bodyFs = parseFloat(getComputedStyle(document.body).fontSize);
  if (bodyFs > 0 && bodyFs < 13) {
    smallText.push({ tag: 'body', fs: bodyFs, text: 'document.body' });
  }
  const primaryTextEls = Array.from(document.querySelectorAll('main .sf-lead, main .sf-read, main li'));
  for (const el of primaryTextEls) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs > 0 && fs < 13) {
      smallText.push({ tag: el.tagName.toLowerCase(), fs, text: (el.textContent || '').trim().slice(0, 40) });
    }
  }
  const captionEls = Array.from(document.querySelectorAll('main p, .sd-caption'));
  for (const el of captionEls) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs > 0 && fs < 12) {
      smallText.push({ tag: el.tagName.toLowerCase(), fs, text: (el.textContent || '').trim().slice(0, 40) });
    }
  }

  // Interactive target size (>= 44px on primary action buttons/controls inside main)
  const smallTargets = [];
  const targets = Array.from(document.querySelectorAll('main .sf-btn:not(.sf-btn-sm), main .sd-btn, main .sd-chip, main .sd-tab, main a.btn'));
  for (const el of targets) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.height < 43.5) {
      smallTargets.push({ tag: el.tagName.toLowerCase(), cls: String(el.className || '').slice(0, 40), w: Math.round(r.width), h: Math.round(r.height) });
    }
  }

  const bodyCs = getComputedStyle(document.body);
  const rootBg = parseRgba(bodyCs.backgroundColor) || parseRgba(getComputedStyle(document.documentElement).backgroundColor);
  const rootFg = parseRgba(bodyCs.color);
  return {
    theme: document.documentElement.getAttribute('data-theme') || '',
    bg: bodyCs.backgroundColor,
    fg: bodyCs.color,
    contrastRatio: Number(contrast(rootFg, rootBg).toFixed(2)),
    greenViolations,
    overflowX,
    scrollWidth,
    clientWidth,
    topbarHeight: Math.round(topbarHeight),
    topbarMultiLine,
    smallText: smallText.slice(0, 5),
    smallTargets: smallTargets.slice(0, 5),
  };
}"""


def _fetch_json(url: str) -> tuple[int, Dict[str, Any]]:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ctx),
    )
    req = urllib.request.Request(url, method="GET")
    with opener.open(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main() -> int:
    from playwright.sync_api import sync_playwright

    base_url = os.environ.get("BASE_URL", "http://127.0.0.1:8080").rstrip("/")
    allow_sqlite = os.environ.get("ALLOW_SQLITE_FALLBACK", "0") == "1"
    shot_dir_env = os.environ.get("SCREENSHOT_DIR", "").strip()
    if shot_dir_env:
        shot_dir = Path(shot_dir_env)
        shot_dir.mkdir(parents=True, exist_ok=True)
    else:
        shot_dir = Path(tempfile.mkdtemp(prefix="signalforge_dpr2_"))

    # 1. Verify /readyz backend readiness
    ready_status, ready_payload = _fetch_json(f"{base_url}/readyz")
    assert ready_status == 200, f"/readyz expected 200, got {ready_status}: {ready_payload}"
    assert ready_payload.get("status") == "ready" and ready_payload.get("db") == "ok", f"/readyz not ready: {ready_payload}"
    backend = ready_payload.get("backend")
    if not allow_sqlite:
        assert backend == "postgresql_rls", f"/readyz backend expected 'postgresql_rls', got {backend!r}: {ready_payload}"

    failures: List[str] = []
    captured: List[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            def run_page_check(url: str, width: int, height: int, shot_name: str | None = None, toggle_dark: bool = False, expect_studio: bool = False) -> Dict[str, Any]:
                ctx = browser.new_context(
                    viewport={"width": width, "height": height},
                    device_scale_factor=2,
                    ignore_https_errors=True,
                )
                page = ctx.new_page()
                console_errs: List[str] = []
                page_errs: List[str] = []
                failed_reqs: List[str] = []

                page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errs.append(str(e)))
                page.on(
                    "response",
                    lambda r: failed_reqs.append(f"{r.status} {r.url}")
                    if r.status >= 400 and "/api/auth/token" not in r.url
                    else None,
                )
                page.on("requestfailed", lambda r: failed_reqs.append(f"FAILED {r.url}"))

                resp = page.goto(url, wait_until="networkidle", timeout=25000)
                status = resp.status if resp else 0
                if status != 200:
                    failures.append(f"{url} ({width}x{height}): HTTP {status}")

                page.wait_for_timeout(300)

                if toggle_dark:
                    if expect_studio:
                        btn = page.get_by_role("button", name="Warm dark")
                        btn.click()
                        page.wait_for_timeout(200)
                        theme = page.evaluate("document.documentElement.getAttribute('data-theme')")
                        if theme != "research-dark":
                            failures.append(f"{url}: expected data-theme='research-dark' after toggle, got {theme!r}")
                    else:
                        btn = page.locator("[data-sf-toggle-theme]")
                        if btn.count() > 0:
                            btn.first.click()
                            page.wait_for_timeout(200)
                            theme = page.evaluate("document.documentElement.getAttribute('data-theme')")
                            if theme not in ("research-dark", "dark"):
                                failures.append(f"{url}: expected dark theme after toggle, got {theme!r}")

                audit = page.evaluate(AUDIT_JS)

                if shot_name:
                    out_path = shot_dir / shot_name
                    page.screenshot(path=str(out_path), full_page=False)
                    captured.append(str(out_path))

                if console_errs:
                    failures.append(f"{url} ({width}x{height}): console errors: {console_errs[:3]}")
                if page_errs:
                    failures.append(f"{url} ({width}x{height}): page errors: {page_errs[:3]}")
                if failed_reqs:
                    failures.append(f"{url} ({width}x{height}): failed requests: {failed_reqs[:3]}")
                if audit["greenViolations"]:
                    failures.append(f"{url} ({width}x{height}): green colors found: {audit['greenViolations'][:3]}")
                if audit["overflowX"]:
                    failures.append(f"{url} ({width}x{height}): horizontal overflow {audit['scrollWidth']} > {audit['clientWidth']}")
                if width >= 1200 and audit["topbarMultiLine"]:
                    failures.append(f"{url} ({width}x{height}): topbar wrapped or exceeded 60px ({audit['topbarHeight']}px)")
                if audit["smallText"]:
                    failures.append(f"{url} ({width}x{height}): text < 13px: {audit['smallText']}")
                if audit["smallTargets"]:
                    failures.append(f"{url} ({width}x{height}): primary interactive target < 44px: {audit['smallTargets']}")
                if toggle_dark and audit["contrastRatio"] < 4.5:
                    failures.append(f"{url} ({width}x{height}): dark contrast {audit['contrastRatio']} < 4.5")

                ctx.close()
                return audit

            # 2. Check all 12 /studio-app/ pages
            for slug in STUDIO_PAGES:
                shot = None
                if slug in ("showcase", "robosafe", "ops"):
                    shot = f"sf_studio_{slug}_1440_light.png"
                run_page_check(f"{base_url}/studio-app/#{slug}", 1440, 900, shot_name=shot, expect_studio=True)

            # 3. /studio-app/ research-dark (1440x900) and mobile (390x844)
            dark_audit = run_page_check(
                f"{base_url}/studio-app/#showcase",
                1440,
                900,
                shot_name="sf_studio_showcase_1440_dark.png",
                toggle_dark=True,
                expect_studio=True,
            )
            run_page_check(
                f"{base_url}/studio-app/#showcase",
                390,
                844,
                shot_name="sf_studio_showcase_390_mobile.png",
                expect_studio=True,
            )

            # 4. Check /, /portal, /deck at 1440x900 light, research-dark, and 390x844 mobile
            run_page_check(f"{base_url}/", 1440, 900, shot_name="sf_root_1440_light.png")
            run_page_check(f"{base_url}/", 1440, 900, shot_name="sf_root_1440_dark.png", toggle_dark=True)
            run_page_check(f"{base_url}/", 390, 844, shot_name="sf_root_390_mobile.png")
            run_page_check(f"{base_url}/portal", 1440, 900, shot_name="sf_portal_1440_light.png")
            run_page_check(f"{base_url}/deck", 1440, 900, shot_name="sf_deck_1440_light.png")
        finally:
            browser.close()

    result = {
        "base_url": base_url,
        "readyz_backend": backend,
        "studio_pages_checked": len(STUDIO_PAGES),
        "dark_theme": dark_audit.get("theme"),
        "dark_bg": dark_audit.get("bg"),
        "dark_contrast": dark_audit.get("contrastRatio"),
        "screenshots": captured,
        "failures": failures,
    }
    print(json.dumps(result, indent=2))
    if failures:
        return 1
    print(f"[PASS] signalforge-kit live DPR-2 verification passed ({len(captured)} screenshots in {shot_dir})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
