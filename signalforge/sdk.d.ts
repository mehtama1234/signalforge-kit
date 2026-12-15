export class SignalForgeClient {
  constructor(baseUrl?: string, opts?: { apiKey?: string });
  useApiKey(apiKey: string): void;
  healthz(): Promise<Record<string, unknown>>;
  register(email: string, password: string, role?: string): Promise<Record<string, unknown>>;
  login(email: string, password: string): Promise<Record<string, unknown>>;
  createApiKey(label?: string): Promise<Record<string, unknown>>;
  listApiKeys(): Promise<{ ok: boolean; keys: Array<Record<string, unknown>> }>;
  revokeApiKey(keyId: string): Promise<{ ok: boolean; key_id: string; revoked: boolean }>;
  runHistory(): Promise<{ ok: boolean; tenant_id: string; count: number; runs: Array<Record<string, unknown>> }>;
  verifyRun(runId: string): Promise<{ ok: boolean; integrity_valid: boolean; stored_sha256: string; recomputed_sha256: string }>;
  createWebhook(url: string, events?: string[]): Promise<Record<string, unknown>>;
  testWebhook(webhookId: string, eventType?: string): Promise<Record<string, unknown>>;
  call(method: "GET" | "POST" | "DELETE", path: string, body?: Record<string, unknown> | null): Promise<Record<string, unknown>>;
  downloadBytes(path: string): Promise<Uint8Array>;
}
