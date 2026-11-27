"use client";
import { useState } from "react";
import { Async } from "@/components/action";
import { ErrorBox, PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { Chat } from "./chat";
import { Picker } from "./picker";
import { SideBySide } from "./side-by-side";

/** Pick a job and candidates -> a side-by-side table built by code (0 model calls) -> a chat grounded in that table. */
export default function Compare() {
  const jobs = useApi("jobs", api.jobs);
  const [picked, setPicked] = useState("");
  const jobId = picked || jobs.data?.find((j) => j.status === "open")?.id || "";
  const ranking = useApi(`ranking:${jobId}`, () => (jobId ? api.ranking(jobId) : Promise.resolve({ ranked: [], others: [] })));
  const [chosen, setChosen] = useState<Record<string, string[]>>({});
  const ids = chosen[jobId] ?? ranking.data?.ranked.slice(0, 3).map((c) => c.app_id) ?? [];
  const key = ids.join(",");
  const table = useApi(`table:${jobId}:${key}`, () =>
    ids.length ? api.compareTable(jobId, ids) : Promise.resolve({ job_id: jobId, title: "", order_rule: "", requirements: [], candidates: [], ties: [] }));

  return (
    <>
      <PageTitle title="Compare" sub="Side by side, in rank order. Every quote in the table was checked against the resume." />
      {jobs.error && <ErrorBox error={jobs.error} onRetry={jobs.reload} />}
      <Panel className="mb-6">
        <label className="mb-4 flex flex-wrap items-center gap-3 font-medium">Job
          <select className="rounded-lg border border-input bg-card px-3 py-2" value={jobId} onChange={(e) => setPicked(e.target.value)}>
            {jobs.data?.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
          </select>
        </label>
        <Async q={ranking} what="Loading the candidates">
          {(r) => <Picker cards={[...r.ranked, ...r.others]} ids={ids} onChange={(next) => setChosen((c) => ({ ...c, [jobId]: next }))} />}
        </Async>
      </Panel>
      {ids.length > 0 && (
        <>
          <Panel title="Side by side" className="mb-6">
            <Async q={table} what="Building the table">
              {(t) => (
                <>
                  <SideBySide table={t} />
                  <p className="mt-4 text-muted-foreground"><b className="text-foreground">Order:</b> {t.order_rule}</p>
                  {t.ties.map((tie) => (
                    <p key={tie.app_ids.join()} className="text-muted-foreground">Tied at {tie.match}%: {tie.rule}.</p>
                  ))}
                </>
              )}
            </Async>
          </Panel>
          <Panel title="Ask about them">
            <Chat key={`${jobId}:${key}`} jobId={jobId} appIds={ids} />
          </Panel>
        </>
      )}
    </>
  );
}
