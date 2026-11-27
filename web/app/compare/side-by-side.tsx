import Link from "next/link";
import type { ReactNode } from "react";
import { Mark } from "@/components/marks";
import { Explained, MATCH_DEFINITION, MatchCell, REWARD_TIP, RISK_TIP } from "@/components/match";
import { Bar } from "@/components/common";
import type { CompareTable, TableCandidate } from "@/lib/types";

const TH = "sticky left-0 z-10 bg-card py-2 pr-4 text-left align-top font-medium text-muted-foreground";

function Row({ head, cells }: { head: ReactNode; cells: ReactNode[] }) {
  return (
    <tr className="border-t border-border">
      <th scope="row" className={TH}>{head}</th>
      {cells.map((c, i) => <td key={i} className="min-w-56 px-3 py-2 align-top">{c}</td>)}
    </tr>
  );
}

/** Columns = the picked candidates in code-rank order; rows = the numbers, then every requirement with its checked quote. */
export function SideBySide({ table }: { table: CompareTable }) {
  const cs = table.candidates;
  const reqs = table.requirements; // must-haves first
  const cell = (f: (c: TableCandidate) => ReactNode) => cs.map(f);

  return (
    <div className="overflow-x-auto">
      <table className="w-full" aria-label="Side-by-side comparison">
        <thead>
          <tr>
            <th className={TH}><span className="sr-only">Row</span></th>
            {cs.map((c) => (
              <th key={c.app_id} scope="col" className="px-3 pb-3 text-left align-bottom">
                <Link href={`/applications/${c.app_id}`} className="text-lg font-semibold text-primary hover:underline">{c.name}</Link>
                <div className="font-mono text-sm font-normal text-muted-foreground">{c.app_id}</div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <Row head="Rank" cells={cell((c) => c.rank ? <span className="text-xl font-semibold">{c.rank}</span> : <span className="text-warning-ink">not ranked: {c.reason}</span>)} />
          <Row head={<Explained label="Match %" tip={MATCH_DEFINITION} />} cells={cell((c) => <MatchCell c={{ ...c, score: c.match }} />)} />
          <Row head="Notice (days)" cells={cell((c) => c.notice_days ?? "not stated")} />
          <Row head={<Explained label="Risk" tip={RISK_TIP} />} cells={cell((c) => <Bar value={c.risk} max={10} label="Risk" tone="red" />)} />
          <Row head={<Explained label="Reward" tip={REWARD_TIP} />} cells={cell((c) => <Bar value={c.reward} max={10} label="Reward" tone="green" />)} />
          <Row head="Flags" cells={cell((c) => c.flags.length ? <span className="text-sm text-warning-ink">{c.flags.join("; ")}</span> : <span className="text-muted-foreground">none</span>)} />
          {reqs.map((r) => (
            <Row key={r.id}
              head={<span className="text-foreground">{r.text}<span className="block text-sm font-normal text-muted-foreground">{r.must ? "must-have" : "nice-to-have"} · weight {r.weight}</span></span>}
              cells={cell((c) => {
                const x = c.requirements.find((q) => q.id === r.id);
                if (!x) return "–";
                return (
                  <div className="flex gap-2">
                    <Mark r={x} />
                    <span className="line-clamp-2 text-sm italic text-foreground/85" title={x.quote ?? "no checked quote"}>
                      {x.quote ? `“${x.quote}”` : <span className="not-italic text-muted-foreground">no checked quote</span>}
                    </span>
                  </div>
                );
              })} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
