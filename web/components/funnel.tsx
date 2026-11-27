"use client";
import { api } from "@/lib/api";
import { STAGES, useApi } from "@/lib/use-api";

export const STAGE_COLOR: Record<string, string> = {
  new: "bg-slate-400", screened: "bg-indigo-300", shortlisted: "bg-indigo-500", interview: "bg-indigo-700",
  offer: "bg-emerald-400", hired: "bg-emerald-600", rejected: "bg-red-400", withdrawn: "bg-slate-300", needs_human: "bg-amber-400",
};

/** One job's pipeline as a stacked bar, every non-zero stage named with its count underneath. */
export function FunnelBar({ jobId, big = false }: { jobId: string; big?: boolean }) {
  const q = useApi(`funnel:${jobId}`, () => api.funnel(jobId));
  if (q.error) return <span className="text-sm text-red-700">funnel: {q.error}</span>;
  if (!q.data) return <span className="text-sm text-muted">…</span>;
  const parts = STAGES.map((s) => [s, q.data?.[s] ?? 0] as const).filter(([, n]) => n > 0);
  const total = parts.reduce((a, [, n]) => a + n, 0);
  if (!total) return <span className="text-sm text-muted">Nobody yet</span>;
  return (
    <div className="min-w-48">
      <div className={`flex overflow-hidden rounded-full bg-slate-100 ${big ? "h-5" : "h-2.5"}`} aria-hidden>
        {parts.map(([s, n]) => (
          <div key={s} className={STAGE_COLOR[s]} style={{ width: `${(n / total) * 100}%` }} />
        ))}
      </div>
      <ul className="mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-sm text-muted" aria-label="People per stage">
        {parts.map(([s, n]) => (
          <li key={s} className="flex items-center gap-1">
            <span className={`inline-block size-2.5 rounded-full ${STAGE_COLOR[s]}`} aria-hidden />
            {s.replace("_", " ")} <b className="text-ink tabular-nums">{n}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}
