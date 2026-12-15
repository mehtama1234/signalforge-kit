/**
 * SignalForge Kit — Universal Zero-Dependency ESM JavaScript / TypeScript Client
 * Works in Node.js 18+ and modern browsers.
 */
export class SignalForgeClient {
  constructor(baseUrl = "http://127.0.0.1:8400", { apiKey = "" } = {}) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this._token = "";
    this._apiKey = apiKey;
  }

  useApiKey(apiKey) {
    this._apiKey = apiKey;
  }

  _authHeaders() {
    if (this._apiKey) return { "X-API-Key": this._apiKey };
    if (this._token) return { Authorization: `Bearer ${this._token}` };
    return {};
  }

  async _request(method, path, body = null, auth = true) {
    const headers = auth ? this._authHeaders() : {};
    if (body !== null) headers["Content-Type"] = "application/json";
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
    const txt = await resp.text();
    const data = txt ? JSON.parse(txt) : {};
    if (!resp.ok) throw new Error(`HTTP ${resp.status} on ${method} ${path}: ${JSON.stringify(data)}`);
    return data;
  }

  healthz() { return this._request("GET", "/healthz", null, false); }
  async register(email, password, role = "founder") {
    const res = await this._request("POST", "/api/auth/register", { email, password, role }, false);
    if (res.token) this._token = res.token;
    return res;
  }
  async login(email, password) {
    const res = await this._request("POST", "/api/auth/login", { email, password }, false);
    if (res.token) this._token = res.token;
    return res;
  }
  createApiKey(label = "JS Key") { return this._request("POST", "/api/keys", { label }); }
  listApiKeys() { return this._request("GET", "/api/keys"); }
  revokeApiKey(keyId) { return this._request("DELETE", `/api/keys/${keyId}`); }
  runHistory() { return this._request("GET", "/api/runs/history"); }
  verifyRun(runId) { return this._request("GET", `/api/runs/${runId}/verify`); }
  createWebhook(url, events = ["run.completed"]) { return this._request("POST", "/api/webhooks", { url, events }); }
  testWebhook(webhookId, eventType = "run.completed") { return this._request("POST", "/api/webhooks/test", { webhook_id: webhookId, event_type: eventType }); }
  call(method, path, body = null) { return this._request(method.toUpperCase(), path.startsWith("/") ? path : `/${path}`, body); }
  async downloadBytes(path) {
    const clean = path.startsWith("/") ? path : `/${path}`;
    const resp = await fetch(`${this.baseUrl}${clean}`, { headers: this._authHeaders() });
    if (!resp.ok) throw new Error(`HTTP ${resp.status} on GET ${clean}`);
    return new Uint8Array(await resp.arrayBuffer());
  }
}
