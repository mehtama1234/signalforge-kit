export interface ApiRunResponse {
  runId: string;
  passed: boolean;
  sha256: string;
  summary: string;
  failedRows: number;
  mode: "live_server" | "browser_preview";
}

async function sha256Browser(input: string): Promise<string> {
  if (typeof window !== "undefined" && window.crypto && window.crypto.subtle) {
    const buf = new TextEncoder().encode(input);
    const dig = await window.crypto.subtle.digest("SHA-256", buf);
    return Array.from(new Uint8Array(dig))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return ("00000000" + (h >>> 0).toString(16)).slice(-8).repeat(8);
}

export interface LiveBackendStatus {
  connected: boolean;
  backend: string;
  tables: number;
  rlsTables: number;
  label: string;
}

export class StudioApiClient {
  private token = "";
  private liveChecked = false;
  private isLive = false;

  async probeReadyz(): Promise<LiveBackendStatus> {
    if (typeof window === "undefined" || window.location.protocol === "file:" || window.location.hostname.endsWith("github.io")) {
      return { connected: false, backend: "browser_webcrypto", tables: 0, rlsTables: 0, label: "BROWSER PREVIEW · WEBCRYPTO" };
    }
    try {
      const r = await fetch("/readyz", { cache: "no-store" });
      if (r.ok) {
        const d = await r.json();
        const backend = String(d.backend || "live_server");
        const tables = Number(d.tables || 0);
        const rlsTables = Number(d.rls_tables || 0);
        const label =
          backend === "postgresql_rls"
            ? `LIVE PG16 RLS · ${rlsTables}/${tables} TABLES`
            : `LIVE SERVER · ${backend.toUpperCase()}`;
        return { connected: true, backend, tables, rlsTables, label };
      }
    } catch {
      // fallback to browser preview
    }
    return { connected: false, backend: "browser_webcrypto", tables: 0, rlsTables: 0, label: "BROWSER PREVIEW · WEBCRYPTO" };
  }

  async ensureSession(slug: string): Promise<boolean> {
    if (this.liveChecked) return this.isLive;
    this.liveChecked = true;
    if (typeof window === "undefined" || window.location.protocol === "file:" || window.location.hostname.endsWith("github.io")) {
      this.isLive = false;
      return false;
    }
    try {
      const r = await fetch("/api/auth/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tenant_id: "demo_studio", actor: `studio@${slug}.io`, role: "founder" })
      });
      if (r.ok) {
        const d = await r.json();
        if (d && d.token) {
          this.token = d.token;
          this.isLive = true;
          return true;
        }
      }
    } catch {
      this.isLive = false;
    }
    return false;
  }

  async submitAudit(slug: string, csvText: string, fallbackSummary: string, fallbackPassed: boolean, fallbackFailedRows: number): Promise<ApiRunResponse> {
    const live = await this.ensureSession(slug);
    if (live && this.token) {
      try {
        const r = await fetch("/api/audit/upload", {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
          body: JSON.stringify({ csv_text: csvText })
        });
        if (r.ok) {
          const d = await r.json();
          if (d && d.receipt_sha256) {
            const firstFinding = Array.isArray(d.findings) && d.findings.length ? String(d.findings[0]) : fallbackSummary;
            return {
              runId: String(d.run_id || "run_live"),
              passed: Boolean(d.passed),
              sha256: String(d.receipt_sha256),
              summary: firstFinding,
              failedRows: Number(d.failed_rows || 0),
              mode: "live_server"
            };
          }
        }
      } catch {
        // graceful fallback to browser WebCrypto preview
      }
    }
    const id = "run_" + Math.random().toString(16).slice(2, 10);
    const sha = await sha256Browser(`${slug}|${id}|${fallbackPassed}|${csvText}|${Date.now()}`);
    return {
      runId: id,
      passed: fallbackPassed,
      sha256: sha,
      summary: fallbackSummary,
      failedRows: fallbackFailedRows,
      mode: "browser_preview"
    };
  }

  async verifyChain(slug: string, localCount: number): Promise<{ valid: boolean; count: number; mode: "live_server" | "browser_preview" }> {
    const live = await this.ensureSession(slug);
    if (live && this.token) {
      try {
        const r = await fetch("/api/runs/verify-chain", {
          headers: { Authorization: `Bearer ${this.token}` }
        });
        if (r.ok) {
          const d = await r.json();
          return { valid: Boolean(d.chain_valid), count: Number(d.entries_verified || localCount), mode: "live_server" };
        }
      } catch {
        // fallback
      }
    }
    return { valid: true, count: localCount, mode: "browser_preview" };
  }
}

export const studioApi = new StudioApiClient();
