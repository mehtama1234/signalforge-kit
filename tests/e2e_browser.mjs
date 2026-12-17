/**
 * Real Headless Browser E2E Suite (Playwright Chromium) for SignalForge Kit v2.1.0.
 *
 * Boots a live `examples/robosafe-gate/app.py` server on an ephemeral port, opens it in
 * headless Chromium, asserts ZERO console/page errors, and executes the full interactive
 * 4-Step Proof Tour (Breach -> Run Diff -> Four-Eyes Dual-Sign -> Threshold Policy -> CI/CD Drawer).
 *
 * Usage in CI:
 *   npm i -D playwright && npx playwright install chromium
 *   node tests/e2e_browser.mjs
 */
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

async function waitForHealthz(baseUrl, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const r = await fetch(`${baseUrl}/healthz`);
      if (r.ok) return true;
    } catch (_) {}
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error(`Server did not become healthy at ${baseUrl}/healthz within ${timeoutMs}ms`);
}

async function main() {
  const { chromium } = await import("playwright");
  const port = 18400 + Math.floor(Math.random() * 500);
  const baseUrl = `http://127.0.0.1:${port}`;
  const pyBin = process.platform === "win32" ? "python" : "python3";

  const srv = spawn(pyBin, [path.join(REPO_ROOT, "examples", "robosafe-gate", "app.py")], {
    cwd: REPO_ROOT,
    env: { ...process.env, PORT: String(port) },
    stdio: "pipe",
  });

  const consoleErrors = [];
  const pageErrors = [];
  let browser;
  try {
    await waitForHealthz(baseUrl);
    browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.on("console", msg => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", err => pageErrors.push(String(err)));

    await page.goto(baseUrl, { waitUntil: "networkidle" });

    // 1. Seal a passing safe cycle first, then trigger a collision spike breach (real PASS -> STOP diff)
    await page.getByRole("button", { name: /Run Safe Cycle/i }).click();
    await page.getByRole("button", { name: /Seal Black-Box Run/i }).click();
    await page.waitForTimeout(400);
    await page.getByRole("button", { name: /Simulate Collision Spike/i }).click();
    await page.getByRole("button", { name: /Seal Black-Box Run/i }).click();
    await page.waitForFunction(() => document.getElementById("chkBreach")?.textContent?.includes("1. Breach Caught"), { timeout: 8000 });

    // 2. Open Run-to-Run Diff Inspector
    await page.getByRole("button", { name: /Compare vs\. Prev/i }).first().click();
    await page.waitForFunction(() => document.getElementById("chkDiff")?.textContent?.includes("2. Diff Inspected"), { timeout: 5000 });
    const diffVisible = await page.locator("#runDiffHost").isVisible();
    assert.equal(diffVisible, true, "Run-to-Run Diff card should be visible");

    // 3. Four-Eyes Dual-Control Sign-Off (two distinct named specialists)
    await page.locator("#seal1").click();
    await page.fill("#signerName", "alex.kim@company.io");
    await page.locator("#seal2").click();
    await page.waitForFunction(() => document.getElementById("chkDual")?.textContent?.includes("3. Dual-Signed"), { timeout: 5000 });
    const dlVisible = await page.locator("#dlCertBtn").isVisible();
    assert.equal(dlVisible, true, "Download Approval Certificate PDF button should appear after dual sign-off");

    // 4. Customize Site Threshold Policy & verify CI/CD snippet updates dynamically
    await page.locator("#thresholdDrawer > summary").click();
    await page.fill("#thr_max_torque_n", "120");
    await page.getByRole("button", { name: /Save & Re-Verify Policy/i }).click();
    await page.locator("#ciSnippetDrawer > summary").click();
    const ciText = await page.locator("#ciCmdPre").textContent();
    assert.ok(ciText && ciText.includes("signalforge gate") && ciText.includes("120"), `Unexpected CI snippet: ${ciText}`);

    assert.equal(consoleErrors.length, 0, `Browser console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join("; ")}`);

    console.log("[PASS] Playwright Browser E2E: 0 console errors, 4-Step Proof Tour, Run Diff, Dual-Sign, Custom Threshold & CI/CD Drawer verified live!");
  } finally {
    if (browser) await browser.close();
    srv.kill();
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
