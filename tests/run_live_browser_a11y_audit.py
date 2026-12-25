"""Track 3: Live Headless Chromium Browser E2E + WCAG 2.1 AA Accessibility & Overflow Audit."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_app() -> Any:
    app_py = REPO_ROOT / "examples" / "robosafe-gate" / "app.py"
    spec = importlib.util.spec_from_file_location("sf_a11y_robo", str(app_py))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


WCAG_AUDIT_JS = """() => {
  const issues = [];
  if (!document.documentElement.getAttribute("lang")) issues.push("missing_html_lang");
  if (!document.title || !document.title.trim()) issues.push("missing_document_title");
  if (!document.querySelector("main") && !document.querySelector("[role='main']")) issues.push("missing_main_landmark");
  const h1s = document.querySelectorAll("h1");
  if (h1s.length === 0) issues.push("missing_h1");
  document.querySelectorAll("img").forEach((img, i) => {
    if (!img.hasAttribute("alt")) issues.push("img_missing_alt_" + i);
  });
  document.querySelectorAll("button").forEach((btn, i) => {
    const txt = (btn.textContent || btn.getAttribute("aria-label") || "").trim();
    if (!txt) issues.push("button_empty_name_" + i);
  });
  document.querySelectorAll("a[href]").forEach((a, i) => {
    const txt = (a.textContent || a.getAttribute("aria-label") || "").trim();
    if (!txt) issues.push("link_empty_name_" + i);
  });
  const overflowX = document.documentElement.scrollWidth > (document.documentElement.clientWidth + 2);
  return {
    issues,
    overflowX,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth
  };
}"""


def main() -> int:
    from playwright.sync_api import sync_playwright

    app = _load_app()
    report: Dict[str, Any] = {"routes": {}, "interactive_flow": {}}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=Path(td))
        port = srv.server_address[1]
        base = f"http://127.0.0.1:{port}"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    # 1. Audit all key routes at desktop 1440px & mobile 390px
                    for route in ("/", "/landing", "/whitepaper", "/deck", "/docs", "/portal"):
                        for vp_name, w, h in (("desktop_1440", 1440, 900), ("mobile_390", 390, 844)):
                            ctx = browser.new_context(viewport={"width": w, "height": h})
                            page = ctx.new_page()
                            c_errs: List[str] = []
                            p_errs: List[str] = []
                            f_apis: List[str] = []
                            page.on("console", lambda m: c_errs.append(m.text) if m.type == "error" else None)
                            page.on("pageerror", lambda e: p_errs.append(str(e)))
                            page.on("response", lambda r: f_apis.append(f"{r.status} {r.url}") if r.status >= 400 and "/api/auth/token" not in r.url else None)
                            page.goto(f"{base}{route}", wait_until="networkidle", timeout=15000)
                            a11y = page.evaluate(WCAG_AUDIT_JS)
                            report["routes"][f"{route}@{vp_name}"] = {
                                "console_errors": c_errs,
                                "page_errors": p_errs,
                                "failed_apis": f_apis,
                                **a11y,
                            }
                            ctx.close()

                    # 2. Full interactive 4-Step Proof Tour E2E on `/`
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                    page = ctx.new_page()
                    c_errs2: List[str] = []
                    p_errs2: List[str] = []
                    page.on("console", lambda m: c_errs2.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: p_errs2.append(str(e)))
                    page.goto(f"{base}/", wait_until="networkidle", timeout=15000)

                    page.get_by_role("button", name="Run Safe Cycle").click()
                    page.get_by_role("button", name="Seal Black-Box Run").click()
                    page.wait_for_timeout(400)
                    page.get_by_role("button", name="Simulate Collision Spike").click()
                    page.get_by_role("button", name="Seal Black-Box Run").click()
                    page.wait_for_function("() => document.getElementById('chkBreach')?.textContent?.includes('1. Breach Caught')", timeout=8000)

                    page.get_by_role("button", name="Compare vs. Prev").first.click()
                    page.wait_for_function("() => document.getElementById('chkDiff')?.textContent?.includes('2. Diff Inspected')", timeout=5000)
                    diff_ok = page.locator("#runDiffHost").is_visible()

                    page.locator("#seal1").click()
                    page.fill("#signerName", "reviewer@example.com")
                    page.locator("#seal2").click()
                    page.wait_for_function("() => document.getElementById('chkDual')?.textContent?.includes('3. Dual-Signed')", timeout=5000)
                    cert_btn_ok = page.locator("#dlCertBtn").is_visible()

                    page.locator("#thresholdDrawer > summary").click()
                    page.fill("#thr_max_torque_n", "120")
                    page.get_by_role("button", name="Save & Re-Verify Policy").click()
                    page.locator("#ciSnippetDrawer > summary").click()
                    ci_txt = page.locator("#ciCmdPre").text_content() or ""

                    report["interactive_flow"] = {
                        "breach_caught": True,
                        "diff_inspected": diff_ok,
                        "dual_signed": cert_btn_ok,
                        "ci_snippet_updated_120": ("signalforge gate" in ci_txt and "120" in ci_txt),
                        "console_errors": c_errs2,
                        "page_errors": p_errs2,
                    }
                    ctx.close()
                finally:
                    browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
