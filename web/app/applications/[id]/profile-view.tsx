"use client";
import Link from "next/link";
import { AlertTriangle, ArrowLeft } from "@/components/icons";
import { Async } from "@/components/action";
import { StageBadge } from "@/components/marks";
import { MatchRing } from "@/components/match-ring";
import { breakdownText, MATCH_DEFINITION, REWARD_TIP, RISK_TIP } from "@/components/match";
import { Badge, LiveBadge, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { Points, Requirements, RiskReward } from "./evidence";
import { EmailsPanel, ErasePanel, NotesPanel } from "./side-panels";
import { ScoreBox } from "./score-box";
import { StagePanel } from "./stage-panel";

export function ProfileView({ id }: { id: string }) {
  const q = useApi(`profile:${id}`, () => api.profile(id));
  const recruiter = useIsRecruiter();
  return (
    <Async q={q} what="Loading the profile">
      {(p) => {
        const c = p.card;
        return (
          <>
            <Link href={`/jobs/${c.job_id}`} className="mb-3 inline-flex items-center gap-1 font-semibold text-primary hover:underline">
              <ArrowLeft size={16} /> Ranking for {c.role}
            </Link>
            {/* the header card: who, for what, where they stand */}
            <section className="mb-6 flex flex-wrap items-center gap-6 rounded-2xl border border-border bg-card p-6 shadow-[0_1px_2px_rgb(31_36_33/0.04)]">
              <div title={MATCH_DEFINITION}><MatchRing value={c.score} /></div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-[2rem] font-bold">{c.name}</h1>
                  {p.live ? <LiveBadge /> : <Badge>sample data</Badge>}
                </div>
                <p className="text-muted-foreground">{c.app_id} · {c.role} · applied {c.applied || "–"} · source: {c.source}</p>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <StageBadge stage={p.stage} />
                  {c.rank ? <Badge tone="accent">rank {c.rank}</Badge> : <Badge tone="amber">not ranked</Badge>}
                  {c.score !== null && <Badge>{breakdownText(c)}</Badge>}
                </div>
              </div>
              <dl className="grid grid-cols-3 gap-6 text-center">
                <div title={RISK_TIP}><dt className="text-sm font-semibold text-muted-foreground">Risk (0-10)</dt><dd className="text-2xl font-bold tabular-nums">{p.risk?.score ?? "–"}</dd></div>
                <div title={REWARD_TIP}><dt className="text-sm font-semibold text-muted-foreground">Reward (0-10)</dt><dd className="text-2xl font-bold tabular-nums">{p.reward?.score ?? "–"}</dd></div>
                <div><dt className="text-sm font-semibold text-muted-foreground">Notice (days)</dt><dd className="text-2xl font-bold tabular-nums">{c.notice_days ?? "–"}</dd></div>
              </dl>
            </section>

            {p.flags.length > 0 && (
              <ul className="mb-6 flex flex-wrap gap-2">
                {p.flags.map((f) => (
                  <li key={f} className="flex items-center gap-2 rounded-xl border border-warning/40 bg-warning-soft px-3 py-1.5 font-medium text-warning-ink">
                    <AlertTriangle size={20} /> {f}
                  </li>
                ))}
              </ul>
            )}

            <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_400px]">
              {/* the evidence */}
              <div className="min-w-0 space-y-6">
                {p.summary && <p className="rounded-2xl bg-primary-soft px-5 py-4 text-lg text-foreground">{p.summary}</p>}
                {p.requirements.length > 0 && <Requirements reqs={p.requirements} />}
                {p.requirements.length > 0 && <ScoreBox reqs={p.requirements} modelOverall={c.model_overall} />}
                <div className="grid gap-6 lg:grid-cols-2">
                  <Points title="Strengths" points={p.strengths} />
                  <Points title="Gaps" points={p.gaps} />
                </div>
                <RiskReward risk={p.risk} reward={p.reward} />
                {p.interview_questions.length > 0 && (
                  <Panel title="Interview questions">
                    <ol className="space-y-3">
                      {p.interview_questions.map((x, i) => (
                        <li key={x} className="flex gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-primary-soft text-sm font-bold text-primary">{i + 1}</span>{x}</li>
                      ))}
                    </ol>
                  </Panel>
                )}
              </div>
              {/* the right rail: what a person does next */}
              <aside className="space-y-6" aria-label="Actions">
                <StagePanel key={p.stage} p={p} onDone={q.reload} />
                <NotesPanel p={p} onDone={q.reload} />
                <EmailsPanel p={p} onDone={q.reload} />
                {recruiter && <ErasePanel p={p} />}
              </aside>
            </div>
          </>
        );
      }}
    </Async>
  );
}
