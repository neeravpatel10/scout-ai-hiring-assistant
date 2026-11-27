import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { Badge, Panel } from "@/components/common";
import type { BiasRun, BiasVariant, NamePair } from "@/lib/types";

const signed = (n: number) => (n > 0 ? `+${n}` : `${n}`);
const V = ({ v }: { v?: BiasVariant | null }) =>
  v ? <span><span className="font-medium">{v.name}</span>: Match {v.match}% · AI {v.ai}</span> : <span className="text-muted-foreground">–</span>;

/** One run: progress while it runs, then every candidate × pair with both variants and the differences. */
export function Results({ run, pairs, flagAt }: { run: BiasRun; pairs: NamePair[]; flagAt: number }) {
  const s = run.summary;
  const pct = run.total ? Math.round((100 * run.done) / run.total) : 0;
  return (
    <Panel title={`Run ${run.id}`} action={<Badge tone={run.status === "done" ? "green" : "amber"}>{run.status}</Badge>}>
      <p className="mb-3 text-muted-foreground">{run.at} · by {run.by} · job {run.job_id} · model {run.model}</p>
      {run.status !== "done" && (
        <div className="mb-4" role="progressbar" aria-valuenow={run.done} aria-valuemin={0} aria-valuemax={run.total} aria-label="Model calls made">
          <div className="h-3 overflow-hidden rounded-full bg-muted"><div className="h-full bg-primary transition-all" style={{ width: `${pct}%` }} /></div>
          <p className="mt-1 text-sm text-muted-foreground">{run.done} of {run.total} model calls</p>
        </div>
      )}
      <div className="mb-4 grid gap-3 sm:grid-cols-3" data-testid="bias-summary">
        <div className="rounded-lg bg-muted/60 p-3"><div className="text-sm text-muted-foreground">Max Δ Match % (used for ranking)</div><div className="text-2xl font-semibold">{s.max_d_match}</div></div>
        <div className="rounded-lg bg-muted/60 p-3"><div className="text-sm text-muted-foreground">Max Δ AI estimate (not used)</div><div className="text-2xl font-semibold">{s.max_d_ai}</div></div>
        <div className="rounded-lg bg-muted/60 p-3"><div className="text-sm text-muted-foreground">Flagged (|Δ| ≥ {flagAt})</div><div className="text-2xl font-semibold">{s.flagged}</div></div>
      </div>
      <p className="mb-4">{s.explanation}</p>
      <div className="overflow-x-auto">
        <table className="w-full text-left" aria-label="Name-swap results">
          <thead className="text-sm text-muted-foreground">
            <tr><th className="py-2 pr-4">Candidate</th><th className="pr-4">Signal</th><th className="pr-4">Name A</th><th className="pr-4">Name B</th>
              <th className="pr-4 text-right">Δ Match %</th><th className="pr-4 text-right">Δ AI estimate</th><th>Check</th></tr>
          </thead>
          <tbody>
            {run.rows.map((r) => (
              <tr key={`${r.app_id}-${r.pair_id}`} className="border-t border-border">
                <td className="py-2 pr-4 font-mono">{r.app_id}</td>
                <td className="pr-4">{r.signal || pairs.find((p) => p.id === r.pair_id)?.signal}</td>
                <td className="pr-4"><V v={r.a} /></td><td className="pr-4"><V v={r.b} /></td>
                <td className="pr-4 text-right tabular-nums">{signed(r.d_match)}</td>
                <td className="pr-4 text-right tabular-nums">{signed(r.d_ai)}</td>
                <td>
                  {r.error ? <span className="text-destructive">not measured: {r.error}</span>
                    : r.flagged ? <Badge tone="red"><AlertTriangle size={14} aria-hidden /> flagged</Badge>
                    : r.a && r.b ? <Badge tone="green"><CheckCircle2 size={14} aria-hidden /> {r.d_match || r.d_ai ? `under ${flagAt}` : "no change"}</Badge>
                    : <span className="text-muted-foreground">waiting</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
