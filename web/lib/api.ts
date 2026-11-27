import type * as T from "./types";

// Same origin: next.config.ts rewrites /api/* to the Scout API, so the httpOnly session cookie is sent with every call.
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "/api";
const UNREACHABLE = "The Scout API is not reachable. Start it with start.ps1 (or uvicorn on SCOUT_API_PORT, default 8077).";

/** The API's own error text ({"detail": "..."}), so a 422 reads "a reason is required to move to rejected". */
export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function call<R>(path: string, init?: RequestInit): Promise<R> {
  let res: Response;
  try {
    res = await fetch(API_URL + path, { cache: "no-store", ...init });
  } catch {
    throw new ApiError(UNREACHABLE, 0);
  }
  if (res.status === 401 && !path.startsWith("/auth/login") && typeof window !== "undefined") {
    // the session ended (8 h) or never existed: back to the login page, then here again
    // a full load on purpose: this runs outside React, and the login page must start clean
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign(`/login?next=${encodeURIComponent(location.pathname)}`);
  }
  const isJson = res.headers.get("content-type")?.includes("application/json");
  const body = isJson ? await res.json() : await res.text();
  if (!res.ok) {
    // the rewrite answers 500 with an HTML page when nothing listens on the API port
    const detail = isJson && typeof body?.detail === "string" ? body.detail : res.status >= 500 ? UNREACHABLE : `HTTP ${res.status}`;
    throw new ApiError(detail, res.status);
  }
  return body as R;
}

const get = <R>(path: string) => call<R>(path);
const send = <R>(method: string, path: string, body?: unknown) =>
  call<R>(path, {
    method,
    ...(body instanceof FormData
      ? { body }
      : body === undefined ? {} : { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }),
  });
const post = <R>(path: string, body?: unknown) => send<R>("POST", path, body ?? {});
const enc = encodeURIComponent;

export const api = {
  me: () => get<T.User>("/auth/me"),
  demoUsers: () => get<T.DemoUser[]>("/auth/demo-users"),
  login: (username: string, password: string) => post<T.User>("/auth/login", { username, password }),
  logout: () => post<unknown>("/auth/logout"),

  settings: () => get<T.Settings>("/settings"),
  setSendMode: (mode: "outbox" | "gmail") => send<T.Settings>("PUT", "/settings/send-mode", { mode }),

  jobs: () => get<T.JobRow[]>("/jobs"),
  job: (id: string) => get<T.Job>(`/jobs/${enc(id)}`),
  draftJob: (input: string | File) => {
    if (typeof input === "string") return post<T.DraftResult>("/jobs/draft", { text: input });
    const form = new FormData();
    form.append("file", input);
    return post<T.DraftResult>("/jobs/draft", form);
  },
  confirmJob: (draft: T.JobDraft) => post<T.Job>("/jobs/confirm", { draft }),
  closeJob: (id: string) => post<T.Job>(`/jobs/${enc(id)}/close`),
  reopenJob: (id: string) => post<T.Job>(`/jobs/${enc(id)}/reopen`),
  ranking: (id: string) => get<T.Ranking>(`/jobs/${enc(id)}/ranking`),
  funnel: (id: string) => get<Record<string, number>>(`/jobs/${enc(id)}/funnel`),

  checkInbox: (source: "gmail" | "sample" | "late") => post<T.InboxResult>("/inbox/check", { source }),
  upload: (file: File, name: string, jobId: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("name", name);
    form.append("job_id", jobId);
    return post<T.Uploaded>("/inbox/upload", form);
  },
  screen: () => post<T.ScreenResult>("/screen"),
  watcher: () => get<T.WatcherState>("/watcher"),
  setWatcher: (live: boolean) => post<T.WatcherState>("/watcher", { live }),

  profile: (id: string) => get<T.Profile>(`/applications/${enc(id)}`),
  moveStage: (id: string, to: string, reason: string) => post<T.Profile>(`/applications/${enc(id)}/stage`, { to, reason }),
  addNote: (id: string, body: string) => post<T.Profile>(`/applications/${enc(id)}/notes`, { body }),
  draftEmail: (id: string, kind: "invite" | "reject" | "resend") => post<T.Draft>(`/applications/${enc(id)}/drafts`, { kind }),
  profileTex: (id: string) => get<string>(`/applications/${enc(id)}/profile.tex`),
  erase: (candidateId: string) => send<T.Erased>("DELETE", `/candidates/${enc(candidateId)}`),

  compareTable: (job_id: string, app_ids?: string[]) => post<T.CompareTable>("/compare/table", { job_id, app_ids }),
  compare: (job_id: string, question: string, session_id?: string, app_ids?: string[]) =>
    post<T.CompareAnswer>("/compare", { job_id, question, session_id, app_ids }),
  drafts: (status: "pending" | "all") => get<T.Draft[]>(`/drafts?status=${status}`),
  approve: (id: string) => post<T.Decision>(`/drafts/${enc(id)}/approve`),
  reject: (id: string) => post<T.Decision>(`/drafts/${enc(id)}/reject`),
  exportAll: () => post<T.Exported>("/export"),
  exportUrl: (jobId: string, ext: "csv" | "md") => `${API_URL}/export/${enc(jobId)}.${ext}`,
  audit: (limit = 200) => get<T.AuditRow[]>(`/audit?limit=${limit}`),

  providers: () => get<T.Provider[]>("/models/providers"),
  modelConfig: () => get<T.ModelConfig>("/models/config"),
  saveModelConfig: (chat: T.SlotPair, embed: T.SlotPair, accept_live_cloud: boolean) =>
    send<T.ModelConfig>("PUT", "/models/config", { chat, embed, accept_live_cloud }),
  saveKey: (provider: string, key: string) => send<T.KeyStatus>("PUT", `/models/keys/${enc(provider)}`, { key }),
  deleteKey: (provider: string) => send<T.KeyStatus>("DELETE", `/models/keys/${enc(provider)}`),
  testModel: (body: { provider: string; model: string; kind: "chat" | "embed"; key?: string; base_url?: string | null }) =>
    post<T.TestResult>("/models/test", body),
  ollamaModels: () => get<T.OllamaList>("/models/ollama"),

  templates: () => get<T.Template[]>("/templates"),
  saveTemplate: (kind: string, subject: string, body: string) => send<T.Template>("PUT", `/templates/${enc(kind)}`, { subject, body }),
  previewTemplate: (kind: string, subject: string, body: string) => post<T.Preview>(`/templates/${enc(kind)}/preview`, { subject, body }),
  resetTemplate: (kind: string) => post<T.Template>(`/templates/${enc(kind)}/reset`),

  biasPairs: () => get<T.PairsInfo>("/bias/pairs"),
  biasRun: (job_id: string, app_ids: string[], pairs: string[]) => post<T.BiasRun>("/bias/run", { job_id, app_ids, pairs }),
  biasRuns: () => get<T.BiasRun[]>("/bias/runs"),
  biasRunOne: (id: string) => get<T.BiasRun>(`/bias/runs/${enc(id)}`),

  gmailStatus: () => get<T.GmailStatus>("/gmail/status"),
  gmailCredentials: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return post<unknown>("/gmail/credentials", form);
  },
  gmailConnect: (kind: "read" | "send") => post<T.GmailStatus>("/gmail/connect", { kind }),
  gmailDisconnect: (kind: "read" | "send") => send<unknown>("DELETE", `/gmail/${kind}`),
  gmailCheck: () => post<T.InboxResult>("/gmail/check"),
};

/** Save text as a file in the browser (the LaTeX profile). */
export function download(name: string, text: string, type = "text/plain") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  a.click();
  URL.revokeObjectURL(url);
}
