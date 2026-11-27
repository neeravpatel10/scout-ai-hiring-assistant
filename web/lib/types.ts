// The API's shapes, from lib/api-types.ts (generated from /openapi.json by builder F:
//   npx openapi-typescript http://127.0.0.1:8077/openapi.json -o web/lib/api-types.ts).
// Everything else imports from here, so a regenerated file only ever touches this one.
import type { components } from "./api-types";

type S = components["schemas"];

export type Settings = S["Settings"];
export type JobRow = S["JobRow"];
export type Requirement = S["Requirement"];
export type Knockout = S["Knockout"];
export type JobDraft = S["JobDraft"];
export type Job = S["Job"];
export type Flag = S["Flag"];
export type DraftResult = S["DraftResult"];
export type Req = S["Req"];
export type Factor = S["Factor"];
export type Point = S["Point"];
// v3 (contract section 3): until F regenerates api-types.ts, the breakdown fields are added by hand here.
export type Breakdown = {
  must_met: number; must_total: number; nice_met: number; nice_total: number; points_met: number; points_total: number;
};
export type Card = S["Card"] & Breakdown;
export type Ranking = { ranked: Card[]; others: Card[] };
export type Draft = S["Draft"];
export type Decision = S["Decision"];
export type HistoryRow = S["StageEvent"];
export type NoteRow = S["Note"];
export type Profile = Omit<S["Profile"], "card"> & { card: Card };
export type Erased = S["Erased"];
export type CompareAnswer = S["CompareAnswer"] & { answered_by: "code" | "model"; unverified: string[] };
export type InboxResult = S["InboxResult"];
export type Uploaded = S["Uploaded"];
export type ScreenResult = S["ScreenResult"];
export type WatchEvent = S["Event"];
export type WatcherState = S["WatcherState"];
export type AuditRow = S["AuditRow"];
export type Exported = S["Exported"];
export type TokenStatus = S["TokenStatus"];
export type GmailStatus = S["GmailStatus"];

// v3 login (contract section 1), hand-written until api-types.ts is regenerated.
export type Role = "recruiter" | "hiring_manager";
export type User = { username: string; display_name: string; role: Role };
export type DemoUser = User & { password: string; can?: string };

// v3 compare table (contract section 2; api/models_ops.py CompareTable): code only, 0 model calls.
export type TableReq = { id: string; text: string; must: boolean; weight: number };
export type TableCell = TableReq & { verdict: string; quote: string | null; verified: boolean }; // quote: CHECKED only
export type TableCandidate = Breakdown & {
  app_id: string; name: string; rank: number | null; reason: string | null; match: number | null;
  evidence_strength: number; notice_days: number | null; risk: number | null; reward: number | null;
  flags: string[]; requirements: TableCell[];
};
export type Tie = { match: number; app_ids: string[]; rule: string };
export type CompareTable = {
  job_id: string; title: string; order_rule: string; requirements: TableReq[]; candidates: TableCandidate[]; ties: Tie[];
};
