"use client";
import Link from "next/link";
import { Async } from "@/components/action";
import { StageBadge } from "@/components/marks";
import { Explained, MATCH_DEFINITION, MatchCell } from "@/components/match";
import { Badge, Empty, ErrorBox, LiveBadge, PageTitle, Panel, Stat } from "@/components/common";
import { api } from "@/lib/api";
import type { Card } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { ChartBar, CheckCircle2, ChevronDown, ListOrdered, Users } from "@/components/icons";
import { JobTabs } from "@/components/job-tabs";
import { RankedTable } from "./ranked-table";

function Name({ c }: { c: Card }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Link href={`/applications/${c.app_id}`} className="font-medium text-primary hover:underline">{c.name}</Link>
      {c.live && <LiveBadge />}
      <span className="font-mono text-sm text-muted-foreground">{c.app_id}</span>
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
        <JobTabs id={id} on="ranking" />
      </PageTitle>
      {job.error && <ErrorBox error={job.error} onRetry={job.reload} />}
      <div className="mb-6 grid grid-cols-3 gap-4">
        <Stat label="Ranked" icon={<ListOrdered size={24} />} value={ranking.data?.ranked.length} hint="every must-have met with a checked quote" />
        <Stat label="Not ranked (a person decides)" icon={<Users size={24} />} tone="amber" value={ranking.data?.others.length} hint="a must-have missing or unclear" />
        <Stat label="Top Match %" icon={<ChartBar size={24} />} tone="green" value={ranking.data ? (top === undefined || top === null ? "–" : `${top}%`) : undefined} hint="requirement points met with a checked quote" />
      </div>
      <Async q={ranking} what="Loading the ranking">
        {({ ranked, others }) => (
          <>
            <Panel title="Ranked" className="mb-6">
              {ranked.length ? <RankedTable ranked={ranked} />
                : <Empty>Nobody ranked yet: load or screen applications in the Inbox.</Empty>}
            </Panel>
            <Panel>
              <details open className="group">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-3 [&::-webkit-details-marker]:hidden">
                  <h2 className="text-lg font-semibold">Not ranked (a person decides) <span className="text-muted-foreground">· {others.length}</span></h2>
                  <ChevronDown size={20} className="text-muted-foreground transition group-open:rotate-180" />
                </summary>
                <div className="mt-4">
              {others.length ? (
                <table className="w-full text-left" aria-label="Not ranked">
                  <thead className="text-sm text-muted-foreground">
                    <tr><th className={TH}>Candidate</th><th className={TH}>Why not ranked</th><th className={TH}><Explained label="Match %" tip={MATCH_DEFINITION} /></th><th className={TH}>Stage</th></tr>
                  </thead>
                  <tbody>
                    {others.map((c) => (
                      <tr key={c.app_id} className="border-t border-border even:bg-subtle/50">
                        <td className="py-3 pr-4"><Name c={c} /></td>
                        <td className="pr-4">{c.reason ?? c.flags.join("; ")}</td>
                        <td className="pr-4"><MatchCell c={c} /></td>
                        <td className="pr-4"><StageBadge stage={c.stage} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : <Empty icon={CheckCircle2}>Everyone who applied is ranked.</Empty>}
                </div>
              </details>
            </Panel>
          </>
        )}
      </Async>
    </>
  );
}
