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
export type Card = S["Card"];
export type Ranking = S["Ranking"];
export type Draft = S["Draft"];
export type Decision = S["Decision"];
export type HistoryRow = S["StageEvent"];
export type NoteRow = S["Note"];
export type Profile = S["Profile"];
export type Erased = S["Erased"];
export type CompareAnswer = S["CompareAnswer"];
export type InboxResult = S["InboxResult"];
export type Uploaded = S["Uploaded"];
export type ScreenResult = S["ScreenResult"];
export type WatchEvent = S["Event"];
export type WatcherState = S["WatcherState"];
export type AuditRow = S["AuditRow"];
export type Exported = S["Exported"];
export type TokenStatus = S["TokenStatus"];
export type GmailStatus = S["GmailStatus"];
