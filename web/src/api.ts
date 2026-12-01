// Every call to the server goes through this file.

export type User = { email: string; role: string; departments: string[] };
export type Citation = { number: number; doc_id: string; title: string; section: string };
export type Answer = {
  status: "answered" | "not_found" | "blocked" | "degraded";
  text: string;
  citations: Citation[];
  cached: boolean;
  interaction_id: string;
};
export type Pending = { token: string; tool: string; args: Record<string, string> };
export type AgentResult = {
  status: "answered" | "needs_approval" | "stopped" | "blocked";
  text: string;
  steps: string[];
  pending: Pending | null;
};
export type Ticket = { id: string; title: string; category: string; status: string };
export type Ops = {
  answers_24h: Record<string, number>;
  p95_latency_ms_24h: number;
  tokens_month: number;
  token_budget: number;
  cost_usd_month: number;
  feedback: { up: number; down: number };
  model: string;
  circuit: string;
  audit_chain_intact: boolean;
};

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const reply = await fetch(path, {
    method,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-Requested-With": "policydesk" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await reply.json().catch(() => null);
  if (!reply.ok) {
    throw new ApiError(data?.error?.message ?? "The server did not answer.", reply.status);
  }
  return data as T;
}

export const api = {
  me: () => call<{ user: User }>("GET", "/api/me"),
  login: (email: string, password: string) =>
    call<{ user: User }>("POST", "/api/login", { email, password }),
  logout: () => call("POST", "/api/logout"),
  ask: (question: string) => call<Answer>("POST", "/api/ask", { question }),
  feedback: (interaction_id: string, rating: 1 | -1) =>
    call("POST", "/api/feedback", { interaction_id, rating }),
  agent: (request: string) => call<AgentResult>("POST", "/api/agent", { request }),
  confirm: (token: string) => call<Ticket>("POST", "/api/agent/confirm", { token }),
  tickets: () => call<{ tickets: Ticket[] }>("GET", "/api/tickets"),
  exportData: () => call<unknown>("GET", "/api/me/data"),
  eraseData: () => call<Record<string, number>>("DELETE", "/api/me/data"),
  ops: () => call<Ops>("GET", "/api/admin/ops"),
};
