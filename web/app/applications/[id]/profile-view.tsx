"use client";
import Link from "next/link";
import { AlertTriangle, ArrowLeft } from "lucide-react";
import { Async } from "@/components/action";
import { StageBadge } from "@/components/marks";
import { Badge, LiveBadge, PageTitle, Panel, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { Points, Requirements, RiskReward } from "./evidence";
import { EmailsPanel, ErasePanel, NotesPanel } from "./side-panels";
import { StagePanel } from "./stage-panel";

export function ProfileView({ id }: { id: string }) {
  const q = useApi(`profile:${id}`, () => api.profile(id));
  return (
    <Async q={q} what="Loading the profile">
      {(p) => {
        const c = p.card;
        return (
          <>
            <Link href={`/jobs/${c.job_id}`} className="mb-3 inline-flex items-center gap-1 text-accent hover:underline">
              <ArrowLeft size={16} aria-hidden /> Ranking for {c.role}
            </Link>
            <PageTitle
              title={c.name}
              sub={<>{c.app_id} · {c.role} · applied {c.applied || "–"} · source: {c.source}</>}
            >
              {p.live ? <LiveBadge /> : <Badge>sample data</Badge>}
              <StageBadge stage={p.stage} />
              {c.rank ? <Badge tone="accent">rank {c.rank}</Badge> : <Badge tone="amber">not ranked</Badge>}
            </PageTitle>

            <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-5">
              <Stat label="Code score (0-100)" value={c.score ?? "–"} />
              <Stat label="Model score (0-100)" value={c.model_overall ?? "–"} hint="kept only to compare" />
              <Stat label="Risk (0-10)" value={p.risk?.score ?? "–"} />
              <Stat label="Reward (0-10)" value={p.reward?.score ?? "–"} />
              <Stat label="Notice (days)" value={c.notice_days ?? "–"} />
            </div>

            {p.flags.length > 0 && (
              <ul className="mb-6 space-y-2">
                {p.flags.map((f) => (
                  <li key={f} className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-amber-900">
                    <AlertTriangle size={18} aria-hidden /> {f}
                  </li>
                ))}
              </ul>
            )}
            {p.summary && <p className="mb-6 text-xl italic text-slate-700">{p.summary}</p>}

            <div className="space-y-6">
              <RiskReward risk={p.risk} reward={p.reward} />
              {p.requirements.length > 0 && <Requirements reqs={p.requirements} />}
              <div className="grid gap-6 lg:grid-cols-2">
                <Points title="Strengths" points={p.strengths} />
                <Points title="Gaps" points={p.gaps} />
              </div>
              {p.interview_questions.length > 0 && (
                <Panel title="Interview questions">
                  <ol className="list-decimal space-y-2 pl-6">
                    {p.interview_questions.map((x) => <li key={x}>{x}</li>)}
                  </ol>
                </Panel>
              )}
              <StagePanel key={p.stage} p={p} onDone={q.reload} />
              <div className="grid gap-6 lg:grid-cols-2">
                <NotesPanel p={p} onDone={q.reload} />
                <EmailsPanel p={p} onDone={q.reload} />
              </div>
              <ErasePanel p={p} />
            </div>
          </>
        );
      }}
    </Async>
  );
}
