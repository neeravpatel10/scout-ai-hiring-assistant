"use client";
import Link from "next/link";
import { Async } from "@/components/action";
import { MustMarks, StageBadge } from "@/components/marks";
import { Explained, MATCH_DEFINITION, MatchCell, REWARD_TIP, RISK_TIP } from "@/components/match";
import { Bar, Badge, Empty, ErrorBox, LiveBadge, PageTitle, Panel, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import type { Card } from "@/lib/types";
import { useApi } from "@/lib/use-api";

function Name({ c }: { c: Card }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Link href={`/applications/${c.app_id}`} className="font-medium text-accent hover:underline">{c.name}</Link>
      {c.live && <LiveBadge />}
      <span className="font-mono text-sm text-muted">{c.app_id}</span>
    </div>
  );
}

const TH = "py-2 pr-4 font-medium";

export function RankingView({ id }: { id: string }) {
  const job = useApi(`job:${id}`, () => api.job(id));
  const ranking = useApi(`ranking:${id}`, () => api.ranking(id));
  const top = ranking.data?.ranked[0]?.score;

  return (
    <>
      <PageTitle
        title={job.data ? `Ranking: ${job.data.title}` : "Ranking"}
        sub="Ranked by code: must-haves are gates, then Match %, then more checked quotes, then shorter notice."
      >
        {job.data && <Badge tone={job.data.status === "open" ? "green" : "gray"}>{job.data.status} · v{job.data.version}</Badge>}
      </PageTitle>
      {job.error && <ErrorBox error={job.error} onRetry={job.reload} />}
      <div className="mb-6 grid grid-cols-3 gap-4">
        <Stat label="Ranked" value={ranking.data?.ranked.length} />
        <Stat label="Not ranked (a person decides)" value={ranking.data?.others.length} />
        <Stat label="Top Match %" value={ranking.data ? (top === undefined || top === null ? "–" : `${top}%`) : undefined} hint="requirement points met with a checked quote" />
      </div>
      <Async q={ranking} what="Loading the ranking">
        {({ ranked, others }) => (
          <>
            <Panel title="Ranked" className="mb-6">
              {ranked.length ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left" aria-label="Ranked candidates">
                    <thead className="text-sm text-muted">
                      <tr>
                        <th className={TH}>Rank</th><th className={TH}>Candidate</th><th className={TH}><Explained label="Match %" tip={MATCH_DEFINITION} /></th>
                        <th className={TH}>Must-haves</th><th className={TH}><Explained label="Risk" tip={RISK_TIP} /></th>
                        <th className={TH}><Explained label="Reward" tip={REWARD_TIP} /></th><th className={TH}>Notice (days)</th><th className={TH}>Stage</th><th className={TH}>Flags</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ranked.map((c) => (
                        <tr key={c.app_id} className="border-t border-line align-middle">
                          <td className="py-3 pr-4 text-xl font-semibold tabular-nums">{c.rank}</td>
                          <td className="pr-4"><Name c={c} /></td>
                          <td className="pr-4"><MatchCell c={c} /></td>
                          <td className="pr-4"><MustMarks must={c.must} /></td>
                          <td className="pr-4"><Bar value={c.risk} max={10} label="Risk" tone="red" /></td>
                          <td className="pr-4"><Bar value={c.reward} max={10} label="Reward" tone="green" /></td>
                          <td className="pr-4 tabular-nums">{c.notice_days ?? "not stated"}</td>
                          <td className="pr-4"><StageBadge stage={c.stage} /></td>
                          <td className="py-2 text-sm">
                            {c.stale && <Badge tone="amber">stale: re-screen</Badge>}
                            {c.flags.filter((f) => !f.startsWith("stale")).map((f) => <div key={f} className="text-amber-800">{f}</div>)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <Empty>Nobody ranked yet: load or screen applications in the Inbox.</Empty>}
            </Panel>
            <Panel title="Not ranked (a person decides)">
              {others.length ? (
                <table className="w-full text-left" aria-label="Not ranked">
                  <thead className="text-sm text-muted">
                    <tr><th className={TH}>Candidate</th><th className={TH}>Why not ranked</th><th className={TH}><Explained label="Match %" tip={MATCH_DEFINITION} /></th><th className={TH}>Stage</th></tr>
                  </thead>
                  <tbody>
                    {others.map((c) => (
                      <tr key={c.app_id} className="border-t border-line">
                        <td className="py-3 pr-4"><Name c={c} /></td>
                        <td className="pr-4">{c.reason ?? c.flags.join("; ")}</td>
                        <td className="pr-4"><MatchCell c={c} /></td>
                        <td className="pr-4"><StageBadge stage={c.stage} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : <Empty>Everyone who applied is ranked.</Empty>}
            </Panel>
          </>
        )}
      </Async>
    </>
  );
}
