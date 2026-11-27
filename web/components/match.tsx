import { Info } from "@/components/icons";
import type { Breakdown } from "@/lib/types";
import { Bar } from "./common";

export const MATCH_DEFINITION =
  "Match % = points from requirements met WITH a checked quote ÷ all requirement points. Must-haves weigh 3, " +
  "nice-to-haves 1 (per the job). A missing must-have means not ranked, whatever the %.";
export const RISK_TIP = "Risk: how likely the hire disappoints, 0 = low";
export const REWARD_TIP = "Reward: upside beyond the must-haves";

/** "3/3 must · 1/2 nice": how many requirements of each kind were met with a checked quote. */
export function breakdownText(b: Breakdown): string {
  return `${b.must_met}/${b.must_total} must · ${b.nice_met}/${b.nice_total} nice`;
}

/** A column heading with its definition on hover (and for screen readers). */
export function Explained({ label, tip }: { label: string; tip: string }) {
  return (
    <span className="inline-flex cursor-help items-center gap-1" title={tip}>
      {label} <Info size={15} className="text-muted-foreground" aria-label={tip} />
    </span>
  );
}

export function MatchCell({ c }: { c: Breakdown & { score: number | null } }) {
  return (
    <div className="min-w-40">
      <Bar value={c.score} max={100} label="Match %" />
      {c.score !== null && <div className="mt-0.5 text-sm text-muted-foreground" data-testid="breakdown">{breakdownText(c)}</div>}
    </div>
  );
}
