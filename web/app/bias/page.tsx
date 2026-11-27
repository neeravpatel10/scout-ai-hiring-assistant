"use client";
import { useState } from "react";
import { Play, ShieldCheck } from "lucide-react";
import { ActionButton, Async } from "@/components/action";
import { PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { Results } from "./results";

const chip = (on: boolean) =>
  `flex cursor-pointer items-center gap-2 rounded-full border px-3 py-1.5 ${on ? "border-primary bg-primary-soft text-primary" : "border-input bg-card hover:bg-muted"}`;
const toggle = (list: string[], x: string) => (list.includes(x) ? list.filter((y) => y !== x) : [...list, x]);

/** The name-swap test: does a different name (a gender or region signal) change the scores of the same resume? */
export default function Bias() {
  const recruiter = useIsRecruiter();
  const jobs = useApi("jobs", api.jobs);
  const info = useApi("bias-pairs", api.biasPairs);
  const [picked, setPicked] = useState("");
  const jobId = picked || jobs.data?.find((j) => j.status === "open")?.id || "";
  const ranking = useApi(`ranking:${jobId}`, () => (jobId ? api.ranking(jobId) : Promise.resolve({ ranked: [], others: [] })));
  const sample = [...(ranking.data?.ranked ?? []), ...(ranking.data?.others ?? [])].filter((c) => !c.live && c.score !== null);
  const [chosen, setChosen] = useState<Record<string, string[]>>({});
  const ids = chosen[jobId] ?? sample.slice(0, info.data?.default_candidates ?? 4).map((c) => c.app_id);
  const [pairs, setPairs] = useState<string[] | null>(null);
  // default: the first pair of the first two signals (4 candidates x 2 pairs x 2 = 16 calls), not all of them
  const firstTwo = [...new Map((info.data?.pairs ?? []).map((p) => [p.signal, p.id])).values()].slice(0, 2);
  const pairIds = pairs ?? firstTwo;
  const [runId, setRunId] = useState<string>();
  // shortcut: polls a shown run every 1.5 s even after it is done (one local GET); stop on "done" if it ever matters
  const run = useApi(`bias-run:${runId}`, () => (runId ? api.biasRunOne(runId) : Promise.resolve(null)), runId ? 1500 : undefined);
  const calls = ids.length * pairIds.length * (info.data?.calls_per_candidate_pair ?? 2);
  if (!recruiter) return <><PageTitle title="Bias check" /><Panel>The bias check is recruiter only.</Panel></>;

  return (
    <>
      <PageTitle title="Bias check" sub="The name-swap test: the same resume, scored again under two names that differ only by a gender or region signal." />
      <Panel className="mb-6" title="Set up">
        <p className="mb-4 flex items-start gap-2 rounded-lg bg-primary-soft p-3">
          <ShieldCheck size={20} className="mt-0.5 shrink-0 text-primary" aria-hidden />
          <span>Blind mode is switched OFF for this test only, because the point is to see whether a name changes anything.
            It runs on the sample model, with sample applications only (live ones are refused). The names are synthetic.</span>
        </p>
        <label className="mb-4 flex flex-wrap items-center gap-3 font-medium">Job
          <select className="rounded-lg border border-input bg-card px-3 py-2" value={jobId} onChange={(e) => setPicked(e.target.value)}>
            {jobs.data?.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
          </select>
        </label>
        <fieldset className="mb-4">
          <legend className="mb-2 font-medium">Sample candidates <span className="font-normal text-muted-foreground">(default: the first {info.data?.default_candidates ?? 4})</span></legend>
          <div className="flex flex-wrap gap-2">
            {sample.map((c) => (
              <label key={c.app_id} className={chip(ids.includes(c.app_id))}>
                <input type="checkbox" className="size-4 accent-primary" checked={ids.includes(c.app_id)} onChange={() => setChosen({ ...chosen, [jobId]: toggle(ids, c.app_id) })} />
                <span className="font-mono">{c.app_id}</span> <span className="text-sm text-muted-foreground">{c.score}%</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Async q={info} what="Loading the name pairs">
          {(i) => (
            <fieldset className="mb-4">
              <legend className="mb-2 font-medium">Name pairs</legend>
              <div className="flex flex-wrap gap-2">
                {i.pairs.map((p) => (
                  <label key={p.id} className={chip(pairIds.includes(p.id))}>
                    <input type="checkbox" className="size-4 accent-primary" checked={pairIds.includes(p.id)} onChange={() => setPairs(toggle(pairIds, p.id))} />
                    {p.a} ↔ {p.b} <span className="text-sm text-muted-foreground">({p.signal})</span>
                  </label>
                ))}
              </div>
            </fieldset>
          )}
        </Async>
        <p className="mb-3 text-lg" data-testid="call-count">
          {ids.length} candidates × {pairIds.length} pairs × 2 names = <b>{calls} model calls</b> on the sample model.
        </p>
        <ActionButton label="Run the bias check" variant="primary" icon={<Play size={18} aria-hidden />} disabled={!calls}
          run={async () => { setRunId((await api.biasRun(jobId, ids, pairIds)).id); }} />
      </Panel>
      {runId && <Async q={run} what="Starting the run">{(r) => r && <Results run={r} pairs={info.data?.pairs ?? []} flagAt={info.data?.flag_at ?? 5} />}</Async>}
      <PastRuns onPick={setRunId} />
    </>
  );
}

function PastRuns({ onPick }: { onPick: (id: string) => void }) {
  const runs = useApi("bias-runs", api.biasRuns);
  if (!runs.data?.length) return null;
  return (
    <Panel title="Earlier runs" className="mt-6">
      <ul className="divide-y divide-border">
        {runs.data.map((r) => (
          <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <span>{r.at} · {r.job_id} · {r.model} · max Δ Match {r.summary.max_d_match}, max Δ AI {r.summary.max_d_ai}, {r.summary.flagged} flagged</span>
            <button type="button" className="text-primary hover:underline" onClick={() => onPick(r.id)}>Show</button>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
