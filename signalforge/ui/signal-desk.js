/* SignalForge Kit — Zero-Build Sense-to-Silicon × Signal Desk UI Component Library */
(function (global) {
  function resolveBase(explicitBase) {
    if (explicitBase !== undefined && explicitBase !== null) return String(explicitBase).replace(/\/$/, "");
    if (window.location.pathname.startsWith("/p/")) {
      const segs = window.location.pathname.split("/").filter(Boolean);
      return "/" + segs.slice(0, 2).join("/");
    }
    return "";
  }

  async function apiFetch(path, { method = "GET", body = null, token = "", apiKey = "", base = undefined } = {}) {
    const headers = {};
    if (body !== null) headers["Content-Type"] = "application/json";
    if (apiKey) headers["X-API-Key"] = apiKey;
    else if (token) headers["Authorization"] = "Bearer " + token;
    const url = resolveBase(base) + path;
    const resp = await fetch(url, { method, headers, body: body !== null ? JSON.stringify(body) : undefined });
    const txt = await resp.text();
    let data = {};
    try { data = txt ? JSON.parse(txt) : {}; } catch (_) { data = { raw: txt }; }
    return { status: resp.status, ok: resp.ok, data };
  }

  async function downloadFile(path, filename, { token = "", apiKey = "", base = undefined } = {}) {
    const headers = {};
    if (apiKey) headers["X-API-Key"] = apiKey;
    else if (token) headers["Authorization"] = "Bearer " + token;
    const resp = await fetch(resolveBase(base) + path, { headers });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function mountAuthBar(container, { defaultEmail = "dev@signalforge.io", defaultPassword = "SignalForge!2026", base = undefined, onAuth = () => {} } = {}) {
    const el = typeof container === "string" ? document.querySelector(container) : container;
    if (!el) return;
    el.innerHTML = `
      <div class="sf-authbar">
        <strong>Account:</strong>
        <input class="sf-input" data-sf-email type="email" value="${defaultEmail}" placeholder="you@company.io" />
        <input class="sf-input" data-sf-pwd type="password" value="${defaultPassword}" placeholder="password (min 8 chars)" />
        <button class="sf-btn sf-btn-primary" data-sf-signup>Sign Up</button>
        <button class="sf-btn" data-sf-signin>Sign In</button>
        <span class="sf-pill" data-sf-status>Demo workspace ready</span>
      </div>`;
    const emailEl = el.querySelector("[data-sf-email]");
    const pwdEl = el.querySelector("[data-sf-pwd]");
    const statusEl = el.querySelector("[data-sf-status]");

    async function doAuth(endpoint, verb) {
      const r = await apiFetch(endpoint, { method: "POST", body: { email: emailEl.value, password: pwdEl.value }, base });
      if (r.ok && r.data.token) {
        statusEl.textContent = verb + ": " + r.data.user.email;
        onAuth(r.data.token, r.data.user, r.data);
      } else {
        statusEl.textContent = "Error: " + (r.data.error || r.status);
        onAuth("", null, r.data);
      }
    }
    el.querySelector("[data-sf-signup]").onclick = () => doAuth("/api/auth/register", "Signed up");
    el.querySelector("[data-sf-signin]").onclick = () => doAuth("/api/auth/login", "Signed in");
  }

  function scrubEdfHeader(uint8Buf) {
    /* Zero-PHI Client-Side De-Identification: overwrite EDF patient (8..88) and recording (88..168) fields in-browser before upload. */
    const out = new Uint8Array(uint8Buf);
    if (out.length >= 168) {
      const pMask = "X X X ANONYMIZED_CLIENT_SIDE".padEnd(80, " ").slice(0, 80);
      const rMask = "Startdate X ANONYMIZED_REC".padEnd(80, " ").slice(0, 80);
      for (let i = 0; i < 80; i++) out[8 + i] = pMask.charCodeAt(i);
      for (let i = 0; i < 80; i++) out[88 + i] = rMask.charCodeAt(i);
    }
    return out;
  }

  function scrubCsvPhi(csvText) {
    /* Zero-PHI Client-Side De-Identification: strip common PHI columns (name, mrn, dob, ssn, email, phone) before upload. */
    const phiCols = new Set(["patient_name", "name", "full_name", "mrn", "dob", "date_of_birth", "ssn", "email", "phone"]);
    const lines = String(csvText || "").split(/\r?\n/).filter(l => l.trim().length > 0);
    if (lines.length < 2) return csvText;
    const hdr = lines[0].split(",");
    const keepIdx = hdr.map((h, i) => (phiCols.has(h.trim().toLowerCase()) ? -1 : i)).filter(i => i >= 0);
    return lines.map(l => {
      const cols = l.split(",");
      return keepIdx.map(i => (cols[i] !== undefined ? cols[i] : "")).join(",");
    }).join("\n");
  }

  function initEditorialChrome() {
    /* Law 1: Live Plain Words <-> Technical Codes toggle + Law 6: Warm Dark Mode toggle */
    let techMode = false;
    const savedTheme = (() => { try { return localStorage.getItem("sf_theme") || "light"; } catch (_) { return "light"; } })();
    if (savedTheme === "dark") document.documentElement.setAttribute("data-theme", "dark");

    document.querySelectorAll("[data-sf-toggle-jargon]").forEach(btn => {
      btn.addEventListener("click", () => {
        techMode = !techMode;
        btn.textContent = techMode ? "Technical codes" : "Plain words";
        document.querySelectorAll("[data-plain][data-tech]").forEach(node => {
          node.textContent = techMode ? node.getAttribute("data-tech") : node.getAttribute("data-plain");
        });
      });
    });

    document.querySelectorAll("[data-sf-toggle-theme]").forEach(btn => {
      btn.textContent = document.documentElement.getAttribute("data-theme") === "dark" ? "Paper light" : "Warm dark";
      btn.addEventListener("click", () => {
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        if (isDark) {
          document.documentElement.removeAttribute("data-theme");
          btn.textContent = "Warm dark";
          try { localStorage.setItem("sf_theme", "light"); } catch (_) {}
        } else {
          document.documentElement.setAttribute("data-theme", "dark");
          btn.textContent = "Paper light";
          try { localStorage.setItem("sf_theme", "dark"); } catch (_) {}
        }
      });
    });

    /* Law 5: Circular Stamp Seals */
    document.querySelectorAll(".sf-stamp").forEach(stamp => {
      stamp.addEventListener("click", () => {
        const stamped = stamp.getAttribute("data-stamped") === "true";
        stamp.setAttribute("data-stamped", stamped ? "false" : "true");
        const stateEl = stamp.querySelector("[data-stamp-state]");
        if (stateEl) stateEl.textContent = stamped ? "NOT YET STAMPED" : "STAMPED · SIGNED";
      });
    });

    /* Keyboard Shortcuts & Visual Legend Modal (? key) */
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        const openModal = document.getElementById("sfHelpModal");
        if (openModal) openModal.remove();
        return;
      }
      if (e.key === "?" && !["INPUT", "TEXTAREA", "SELECT"].includes((document.activeElement || {}).tagName)) {
        if (document.getElementById("sfHelpModal")) return;
        const wrap = document.createElement("div");
        wrap.id = "sfHelpModal";
        wrap.className = "sf-modal-backdrop";
        wrap.onclick = ev => { if (ev.target === wrap) wrap.remove(); };
        wrap.innerHTML = `
          <div class="sf-modal" role="dialog" aria-label="Keyboard shortcuts and visual legend">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <span class="sf-eyebrow">Signal Desk &middot; Quick Guide</span>
              <button type="button" class="sf-btn sf-btn-sm" onclick="document.getElementById('sfHelpModal').remove()">Close (Esc)</button>
            </div>
            <h3>Visual Legend &amp; Shortcuts</h3>
            <div style="display:flex;flex-direction:column;gap:8px;font-size:13.5px;margin-bottom:14px;">
              <div><span class="sf-state-verified">SOLID INK</span> &nbsp;Checked automatically by computer</div>
              <div><span class="sf-state-waiting">DASHED HATCH</span> &nbsp;Waiting on a licensed person to sign</div>
              <div><span class="sf-state-conflict">DOUBLE RULE</span> &nbsp;Rule broken &middot; release stopped</div>
            </div>
            <div style="border-top:1px solid var(--sf-border);padding-top:10px;font-size:13px;display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div><span class="sf-kbd">1</span>–<span class="sf-kbd">4</span> Jump walkthrough steps</div>
              <div><span class="sf-kbd">&larr;</span> <span class="sf-kbd">&rarr;</span> Next / prev deck slide</div>
              <div><span class="sf-kbd">?</span> Open this legend</div>
              <div><span class="sf-kbd">Esc</span> Close modal</div>
            </div>
          </div>`;
        document.body.appendChild(wrap);
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initEditorialChrome);
  } else {
    initEditorialChrome();
  }

  function renderReceipt(target, payload, opts = {}) {
    const el = typeof target === "string" ? document.querySelector(target) : target;
    if (!el) return;
    const d = payload && typeof payload === "object" ? payload : { message: String(payload || "") };
    const passed = d.passed !== undefined ? Boolean(d.passed) : (d.allowed !== undefined ? Boolean(d.allowed) : !d.error);
    const badgeCls = passed ? "sf-state-verified" : "sf-state-conflict";
    const badgeTxt = opts.badgeText || (passed ? "VERIFIED · SEALED IN LOGBOOK" : "STOPPED · RULE BREACH CAUGHT");
    const runId = d.run_id || d.receipt_id || opts.runId || "local-preview";
    const sha = String(d.receipt_sha256 || d.policy_decision_sha256 || d.sha256 || "a4f9e2c1...81c2b094");
    const shortSha = sha.length > 20 ? (sha.slice(0, 10) + "..." + sha.slice(-8)) : sha;
    const summary = opts.summary || (d.analysis && d.analysis.findings && d.analysis.findings[0]) || (passed ? "All checks passed. Ready for human sign-off." : "Release halted automatically until resolved.");
    const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    el.innerHTML = `
      <div class="sf-receipt-card">
        <div class="sf-receipt-head">
          <span class="${badgeCls}">${esc(badgeTxt)}</span>
          <span class="sf-pill">Run: ${esc(runId)}</span>
        </div>
        <p class="sf-read" style="margin:0 0 12px;font-size:14.5px;">${esc(summary)}</p>
        <div class="sf-receipt-grid">
          <div class="sf-receipt-kv"><span>Seal Fingerprint</span><strong>${esc(shortSha)}</strong></div>
          <div class="sf-receipt-kv"><span>Human Sign-Off</span><strong>Waiting on specialist</strong></div>
        </div>
        <details class="sf-drawer" style="margin-top:8px;padding:8px 12px;">
          <summary style="font-size:12.5px;color:var(--sf-muted);">View raw JSON receipt</summary>
          <pre class="sf-pre">${esc(JSON.stringify(d, null, 2))}</pre>
        </details>
      </div>`;
  }

  function buildClientPdf(filename, title, subtitle, verdict, sha256, lines = []) {
    const escPdf = s => String(s || "").replace(/[^\x20-\x7E]/g, " ").replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
    const cmds = [
      "BT",
      "/F2 16 Tf 48 748 Td (" + escPdf(title).slice(0, 82) + ") Tj",
      "/F1 10 Tf 0 -18 Td (" + escPdf(subtitle).slice(0, 96) + ") Tj",
      "/F2 12 Tf 0 -24 Td (Verdict: " + escPdf(verdict).slice(0, 72) + ") Tj",
      "/F1 9 Tf 0 -16 Td (SHA-256 Seal: " + escPdf(sha256).slice(0, 72) + ") Tj",
      "0 -14 Td (Generated: " + escPdf(new Date().toISOString()) + ") Tj",
      "0 -20 Td /F2 11 Tf (Findings & Audit Evidence) Tj /F1 9.5 Tf"
    ];
    (lines || []).slice(0, 28).forEach(ln => {
      cmds.push("0 -15 Td (- " + escPdf(ln).slice(0, 96) + ") Tj");
    });
    cmds.push("ET");
    const stream = cmds.join("\n");
    const objs = [
      "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
      "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
      "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
      "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
      "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
      "6 0 obj << /Length " + stream.length + " >> stream\n" + stream + "\nendstream endobj\n"
    ];
    let pdf = "%PDF-1.4\n";
    const offsets = [0];
    objs.forEach(o => { offsets.push(pdf.length); pdf += o; });
    const xrefPos = pdf.length;
    pdf += "xref\n0 " + (objs.length + 1) + "\n0000000000 65535 f \n";
    offsets.slice(1).forEach(off => { pdf += String(off).padStart(10, "0") + " 00000 n \n"; });
    pdf += "trailer << /Size " + (objs.length + 1) + " /Root 1 0 R >>\nstartxref\n" + xrefPos + "\n%%EOF\n";
    const blob = new Blob([pdf], { type: "application/pdf" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename || "signalforge_report.pdf";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    return pdf;
  }

  function downloadJsonBundle(filename, obj) {
    const blob = new Blob([JSON.stringify(obj, null, 2)], { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename || "signalforge_evidence_bundle.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  global.SignalDesk = { resolveBase, apiFetch, downloadFile, buildClientPdf, downloadJsonBundle, mountAuthBar, renderReceipt, scrubEdfHeader, scrubCsvPhi, initEditorialChrome };
})(window);
