"use client";
import { useState } from "react";
import { ActionButton } from "@/components/action";
import { ArrowRight } from "@/components/icons";
import { StageBadge } from "@/components/marks";
import { Panel } from "@/components/common";
import { api } from "@/lib/api";
import type { Profile } from "@/lib/types";
import { MANAGER_STAGES, useIsRecruiter } from "@/lib/auth";
import { REJECT_REASONS, STAGES } from "@/lib/use-api";

const FIELD = "rounded-lg border border-input bg-card px-3 py-2";

/** Move a stage. Rejected and withdrawn need a reason (the API refuses without one, and so does this form). */
export function StagePanel({ p, onDone }: { p: Profile; onDone: () => void }) {
  const [to, setTo] = useState(p.stage);
  const recruiter = useIsRecruiter();
  const allowed = recruiter ? STAGES : MANAGER_STAGES; // hiring managers move people only up to interview
  const [why, setWhy] = useState("");
  const [other, setOther] = useState("");
  const needsReason = to === "rejected" || to === "withdrawn";
  const reason = !needsReason ? "" : why === "other" ? `other: ${other.trim()}` : why;
  const ready = to !== p.stage && (!needsReason || (why && (why !== "other" || other.trim())));

  return (
    <Panel title="Stage and history" action={<span className="flex items-center gap-2 text-muted-foreground">now <StageBadge stage={p.stage} /></span>}>
      <div className="flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-sm font-medium">Move to
          <select className={FIELD} value={to} onChange={(e) => setTo(e.target.value)}>
            {(allowed.includes(p.stage) ? allowed : [p.stage, ...allowed]).map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
          </select>
        </label>
        {needsReason && (
          <label className="flex flex-col gap-1 text-sm font-medium">Reason (required)
            <select className={FIELD} value={why} onChange={(e) => setWhy(e.target.value)}>
              <option value="">Choose a reason…</option>
              {REJECT_REASONS.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </label>
        )}
        {needsReason && why === "other" && (
          <label className="flex flex-col gap-1 text-sm font-medium">Say why
            <input className={FIELD} value={other} onChange={(e) => setOther(e.target.value)} placeholder="e.g. took another offer" />
          </label>
        )}
        <ActionButton label="Move" variant="primary" disabled={!ready}
          run={async () => { await api.moveStage(p.card.app_id, to, reason); return `Moved to ${to}.`; }} onDone={onDone} />
      </div>
      {p.history.length > 0 && (
        <ol className="mt-6 space-y-4 border-l-2 border-border pl-5" aria-label="Stage history">
          {[...p.history].reverse().map((h, i) => (
            <li key={h.id ?? i} className="relative">
              <span className="absolute -left-[1.65rem] top-1.5 size-3 rounded-full bg-primary ring-4 ring-card" aria-hidden />
              <div className="flex flex-wrap items-center gap-1.5 text-sm">
                <StageBadge stage={h.from_stage ?? "new"} /> <ArrowRight size={16} className="text-muted-foreground" /> <StageBadge stage={h.to_stage} />
              </div>
              {h.reason && <p className="mt-1 text-sm">Reason: <b>{h.reason}</b></p>}
              <p className="text-sm text-muted-foreground"><span className="font-semibold">{h.actor}</span> · <time className="tabular-nums">{h.at.replace("T", " ").slice(0, 16)}</time></p>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}
