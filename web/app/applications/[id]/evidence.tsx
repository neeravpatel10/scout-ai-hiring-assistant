import { CheckCircle2, XCircle } from "lucide-react";
import { Mark } from "@/components/marks";
import { Bar, Panel } from "@/components/common";
import type { Factor, Point, Req } from "@/lib/types";

function Quote({ r }: { r: Req }) {
  if (!r.evidence) return <p className="mt-1 text-sm text-muted-foreground">No quote: nothing in the application for this.</p>;
  return (
    <blockquote className="mt-2 border-l-4 border-border pl-3">
      <p className="italic">“{r.evidence}”</p>
      {r.checked ? (
        <p className="mt-1 flex items-center gap-1 text-sm font-medium text-emerald-700">
          <CheckCircle2 size={16} aria-hidden /> Quote checked: found in the application ({r.source.replace("_", " ")})
        </p>
      ) : (
        <p className="mt-1 flex items-center gap-1 text-sm font-semibold text-red-700">
          <XCircle size={16} aria-hidden /> Quote NOT found in the application: do not trust this verdict
        </p>
      )}
    </blockquote>
  );
}

export function Requirements({ reqs }: { reqs: Req[] }) {
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {([["Must-haves (gates)", true], ["Nice-to-haves", false]] as const).map(([title, must]) => (
        <Panel key={title} title={title}>
          <ul className="space-y-4" aria-label={title}>
            {reqs.filter((r) => r.must === must).map((r) => (
              <li key={r.id} className="flex gap-3">
                <span className="mt-0.5"><Mark r={r} size={22} /></span>
                <div className="min-w-0 flex-1">
                  <div className="font-semibold">{r.text}</div>
                  <div className="text-sm text-muted-foreground">verdict: {r.verdict.replace("_", " ")} · weight {r.weight} of 3</div>
                  <Quote r={r} />
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      ))}
    </div>
  );
}

export function Points({ title, points }: { title: string; points: Point[] }) {
  return (
    <Panel title={title}>
      <ul className="space-y-3">
        {points.map((p) => (
          <li key={p.text}>
            <div className="font-medium">{p.text}</div>
            <div className="text-sm text-muted-foreground italic">{p.evidence.trim() ? `“${p.evidence}”` : "(an absence: nothing to quote)"}</div>
          </li>
        ))}
        {!points.length && <li className="text-muted-foreground">None recorded.</li>}
      </ul>
    </Panel>
  );
}

export function RiskReward({ risk, reward }: { risk: Factor | null; reward: Factor | null }) {
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {([["Risk", risk, "red"], ["Reward", reward, "green"]] as const).map(([label, f, tone]) => (
        <Panel key={label} title={`${label} (0-10)`}>
          <Bar value={f?.score} max={10} label={label} tone={tone} />
          <p className="mt-2">{f?.reason ?? "Not evaluated yet."}</p>
        </Panel>
      ))}
    </div>
  );
}
