import { Check, X } from "@/components/icons";
import { MATCH_DEFINITION } from "@/components/match";
import { Panel } from "@/components/common";
import type { Req } from "@/lib/types";

/** Every requirement's points, so the Match % can be checked by hand: "9 of 11 points = 82%". */
export function ScoreBox({ reqs, modelOverall }: { reqs: Req[]; modelOverall: number | null }) {
  const total = reqs.reduce((a, r) => a + r.weight, 0);
  const met = reqs.reduce((a, r) => a + (r.verified ? r.weight : 0), 0);
  const pct = total ? Math.round((100 * met) / total) : 0;
  const ordered = [...reqs.filter((r) => r.must), ...reqs.filter((r) => !r.must)];

  return (
    <Panel title="How this score is calculated">
      <p className="mb-4 text-muted-foreground">{MATCH_DEFINITION}</p>
      <table className="w-full text-left" aria-label="Score breakdown">
        <thead className="text-sm text-muted-foreground">
          <tr><th className="py-1 pr-4">Requirement</th><th className="pr-4">Kind</th><th className="pr-4 text-right">Weight</th><th className="pr-4 text-center">Met with a checked quote</th><th className="text-right">Points</th></tr>
        </thead>
        <tbody>
          {ordered.map((r) => (
            <tr key={r.id} className="border-t border-border">
              <td className="py-2 pr-4">{r.text}</td>
              <td className="whitespace-nowrap pr-4">{r.must ? "must-have" : "nice-to-have"}</td>
              <td className="pr-4 text-right tabular-nums">{r.weight}</td>
              <td className="pr-4 text-center">
                {r.verified
                  ? <Check size={20} strokeWidth={3} className="inline text-success-ink" aria-label="yes" />
                  : <X size={20} strokeWidth={3} className="inline text-danger-ink" aria-label="no" />}
              </td>
              <td className="whitespace-nowrap text-right tabular-nums">{r.verified ? r.weight : 0} of {r.weight}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-4 text-xl font-semibold" data-testid="sum-line">{met} of {total} points = {pct}%</p>
      <p className="mt-3 text-muted-foreground">
        AI&apos;s own estimate (not used for ranking): <b className="text-foreground">{modelOverall ?? "–"}</b>{modelOverall !== null && " / 100"}
      </p>
    </Panel>
  );
}
