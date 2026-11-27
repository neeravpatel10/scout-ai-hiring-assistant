"use client";
import { api } from "@/lib/api";
import { STAGES, useApi } from "@/lib/use-api";

export const STAGE_COLOR: Record<string, string> = {
  // the calm sequential teal ramp for the forward stages; closed ones in their status colours
  new: "bg-stage-1", screened: "bg-stage-2", shortlisted: "bg-stage-3", interview: "bg-stage-4",
  offer: "bg-stage-5", hired: "bg-stage-6", rejected: "bg-destructive", withdrawn: "bg-input", needs_human: "bg-warning",
};

/** One job's pipeline as a stacked bar, every non-zero stage named with its count underneath. */
export function FunnelBar({ jobId, big = false }: { jobId: string; big?: boolean }) {
  const q = useApi(`funnel:${jobId}`, () => api.funnel(jobId));
  if (q.error) return <span className="text-sm text-danger-ink">funnel: {q.error}</span>;
  if (!q.data) return <span className="text-sm text-muted-foreground">…</span>;
  const parts = STAGES.map((s) => [s, q.data?.[s] ?? 0] as const).filter(([, n]) => n > 0);
  const total = parts.reduce((a, [, n]) => a + n, 0);
  if (!total) return <span className="text-sm text-muted-foreground">Nobody yet</span>;
  return (
    <div className="min-w-48">
      <div className={`flex overflow-hidden rounded-full bg-muted ${big ? "h-5" : "h-2.5"}`} aria-hidden>
        {parts.map(([s, n]) => (
          <div key={s} className={STAGE_COLOR[s]} style={{ width: `${(n / total) * 100}%` }} />
        ))}
      </div>
      <ul className="mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-sm text-muted-foreground" aria-label="People per stage">
        {parts.map(([s, n]) => (
          <li key={s} className="flex items-center gap-1">
            <span className={`inline-block size-2.5 rounded-full ${STAGE_COLOR[s]}`} aria-hidden />
            {s.replace("_", " ")} <b className="text-foreground tabular-nums">{n}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}
