/**
 * Real Headless Browser E2E Suite (Playwright Chromium) for SignalForge Kit v2.1.0.
 *
 * Boots a live `examples/robosafe-gate/app.py` server on an ephemeral port when `BASE_URL`
 * is unset, or targets `process.env.BASE_URL` directly when provided (e.g. Docker Compose + Postgres 16 RLS).
 * Asserts ZERO console/page errors, and executes the full interactive 4-Step Proof Tour
 * (Breach -> Run Diff -> Four-Eyes Dual-Sign -> Threshold Policy -> CI/CD Drawer) + `/studio-app/` check.
 *
 * Usage:
 *   node tests/e2e_browser.mjs
 *   BASE_URL=http://127.0.0.1:8080 node tests/e2e_browser.mjs
 */
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import https from "node:https";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

async function waitForHealthz(baseUrl, timeoutMs = 15000) {
  const start = Date.now();
  const target = new URL(`${baseUrl}/healthz`);
  const mod = target.protocol === "https:" ? https : http;
  while (Date.now() - start < timeoutMs) {
    try {
      const ok = await new Promise(resolve => {
        const req = mod.request(
          target,
          { method: "GET", rejectUnauthorized: false, timeout: 3000 },
          res => {
            res.resume();
            resolve(res.statusCode >= 200 && res.statusCode < 300);
          }
        );
        req.on("error", () => resolve(false));
        req.on("timeout", () => {
          req.destroy();
          resolve(false);
        });
        req.end();
      });
      if (ok) return true;
    } catch (_) {}
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error(`Server did not become healthy at ${baseUrl}/healthz within ${timeoutMs}ms`);
}

async function loadPlaywright() {
  try {
    return await import("playwright");
  } catch (_) {
    const siblingPw = path.resolve(REPO_ROOT, "..", "signal-desk-ui", "node_modules", "playwright", "index.mjs");
    if (fs.existsSync(siblingPw)) {
      return await import(pathToFileURL(siblingPw).href);
    }
    throw new Error("playwright_package_not_found");
  }
}

async function findChromiumExecutable() {
  if (process.env.PLAYWRIGHT_EXECUTABLE_PATH && fs.existsSync(process.env.PLAYWRIGHT_EXECUTABLE_PATH)) {
    return process.env.PLAYWRIGHT_EXECUTABLE_PATH;
  }
  const cacheDirs = [
    process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "ms-playwright") : "",
    process.env.HOME ? path.join(process.env.HOME, ".cache", "ms-playwright") : "",
  ].filter(Boolean);
  for (const dir of cacheDirs) {
    if (!fs.existsSync(dir)) continue;
    const entries = fs.readdirSync(dir).filter(n => n.startsWith("chromium_headless_shell-") || n.startsWith("chromium-")).sort().reverse();
    for (const entry of entries) {
      const candidates = [
        path.join(dir, entry, "chrome-headless-shell-win64", "chrome-headless-shell.exe"),
        path.join(dir, entry, "chrome-win64", "chrome.exe"),
        path.join(dir, entry, "chrome-linux", "chrome"),
        path.join(dir, entry, "chrome-headless-shell-linux64", "chrome-headless-shell"),
      ];
      for (const cand of candidates) {
        if (fs.existsSync(cand)) return cand;
      }
    }
  }
  return undefined;
}

async function main() {
  const { chromium } = await loadPlaywright();
  const envBaseUrl = (process.env.BASE_URL || "").trim().replace(/\/+$/, "");
  let baseUrl = envBaseUrl;
  let srv = null;

  if (!baseUrl) {
    const port = 18400 + Math.floor(Math.random() * 500);
    baseUrl = `http://127.0.0.1:${port}`;
    const pyBin = process.platform === "win32" ? "python" : "python3";
    srv = spawn(pyBin, [path.join(REPO_ROOT, "examples", "robosafe-gate", "app.py")], {
      cwd: REPO_ROOT,
      env: { ...process.env, PORT: String(port), PYTHONPATH: REPO_ROOT },
      stdio: "pipe",
    });
  }

  const consoleErrors = [];
  const pageErrors = [];
  let browser;
  try {
    await waitForHealthz(baseUrl);
    try {
      browser = await chromium.launch({ headless: true });
    } catch (_) {
      const execPath = await findChromiumExecutable();
      if (!execPath) throw _;
      browser = await chromium.launch({ headless: true, executablePath: execPath });
    }
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      ignoreHTTPSErrors: true,
    });
    const page = await context.newPage();
    page.on("console", msg => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", err => pageErrors.push(String(err)));

    await page.goto(baseUrl, { waitUntil: "networkidle" });

    // Detect whether target app is RoboSafe Gate or BioTrial Vault
    const isRoboSafe = (await page.getByRole("button", { name: /Run Safe Cycle/i }).count()) > 0;
    if (isRoboSafe) {
      // 1. Seal a passing safe cycle first, then trigger a collision spike breach (real PASS -> STOP diff)
      await page.getByRole("button", { name: /Run Safe Cycle/i }).click();
      await page.getByRole("button", { name: /Seal Black-Box Run/i }).click();
      await page.waitForTimeout(400);
      await page.getByRole("button", { name: /Simulate Collision Spike/i }).click();
      await page.getByRole("button", { name: /Seal Black-Box Run/i }).click();
    } else {
      // BioTrial Vault: scrub & upload passing rows first, then trigger Zero-PHI breach
      await page.getByRole("button", { name: /Upload Scrubbed Rows/i }).click();
      await page.waitForTimeout(400);
      await page.getByRole("button", { name: /Test Zero-PHI Reject/i }).click();
    }
    await page.waitForFunction(() => document.getElementById("chkBreach")?.textContent?.includes("1. Breach Caught"), { timeout: 8000 });

    // 2. Open Run-to-Run Diff Inspector
    await page.getByRole("button", { name: /Compare vs\. Prev/i }).first().click();
    await page.waitForFunction(() => document.getElementById("chkDiff")?.textContent?.includes("2. Diff Inspected"), { timeout: 5000 });
    const diffVisible = await page.locator("#runDiffHost").isVisible();
    assert.equal(diffVisible, true, "Run-to-Run Diff card should be visible");

    // 3. Four-Eyes Dual-Control Sign-Off (two distinct named specialists)
    await page.locator("#seal1").click();
    await page.fill("#signerName", "reviewer@example.com");
    await page.locator("#seal2").click();
    await page.waitForFunction(() => document.getElementById("chkDual")?.textContent?.includes("3. Dual-Signed"), { timeout: 5000 });
    const dlVisible = await page.locator("#dlCertBtn").isVisible();
    assert.equal(dlVisible, true, "Download Approval Certificate PDF button should appear after dual sign-off");

    // 4. Customize Site Threshold Policy & verify CI/CD snippet updates dynamically
    await page.locator("#thresholdDrawer > summary").click();
    if (isRoboSafe) {
      await page.fill("#thr_max_torque_n", "120");
      await page.getByRole("button", { name: /Save & Re-Verify Policy/i }).click();
      await page.locator("#ciSnippetDrawer > summary").click();
      await page.waitForFunction(() => {
        const txt = document.getElementById("ciCmdPre")?.textContent || "";
        return txt.includes("signalforge gate") && txt.includes("120");
      }, { timeout: 8000 });
    } else {
      await page.fill("#thr_min_pass_rate_pct", "92");
      await page.getByRole("button", { name: /Save & Re-Verify Policy/i }).click();
      await page.locator("#ciSnippetDrawer > summary").click();
      await page.waitForFunction(() => {
        const txt = document.getElementById("ciCmdPre")?.textContent || "";
        return txt.includes("signalforge gate") && txt.includes("92");
      }, { timeout: 8000 });
    }

    // 5. Verify /studio-app/ React SPA renders cleanly with 0 console/page errors
    await page.goto(`${baseUrl}/studio-app/#showcase`, { waitUntil: "networkidle" });
    const studioText = await page.locator("#root").innerText();
    assert.ok(studioText.length > 50, "SignalForge Studio app should render inside #root");

    assert.equal(consoleErrors.length, 0, `Browser console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join("; ")}`);

    console.log(`[PASS] Playwright Browser E2E (${baseUrl}): 0 console errors, 4-Step Proof Tour, Run Diff, Dual-Sign, Custom Threshold, CI/CD Drawer & /studio-app/ verified live!`);
  } finally {
    if (browser) await browser.close();
    if (srv) srv.kill();
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
