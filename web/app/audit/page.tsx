"use client";
import { Async } from "@/components/action";
import { FunnelBar } from "@/components/funnel";
import { Empty, PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

function detail(d: Record<string, unknown>): string {
  return Object.entries(d ?? {}).map(([k, v]) => `${k}: ${typeof v === "object" ? JSON.stringify(v) : String(v)}`).join(" · ");
}

export default function Audit() {
  const jobs = useApi("jobs", api.jobs);
  const log = useApi("audit", () => api.audit(200));
  return (
    <>
      <PageTitle title="Audit" sub="Who did what, and when. The log holds ids and numbers only, never names or contact details." />
      <Panel title="Pipeline per job" className="mb-6">
        <Async q={jobs} what="Loading jobs">
          {(rows) => rows.length ? (
            <ul className="grid gap-6 md:grid-cols-2">
              {rows.map((j) => (
                <li key={j.id}>
                  <div className="mb-2 font-semibold">{j.title} <span className="font-normal text-muted-foreground">({j.applicants} applicants)</span></div>
                  <FunnelBar jobId={j.id} big />
                </li>
              ))}
            </ul>
          ) : <Empty>No jobs yet.</Empty>}
        </Async>
      </Panel>
      <Panel title="Audit log (newest first, last 200)">
        <Async q={log} what="Loading the audit log">
          {(rows) => rows.length ? (
            <div className="max-h-[36rem] overflow-auto">
              <table className="w-full text-left" aria-label="Audit log">
                <thead className="sticky top-0 bg-card text-sm text-muted-foreground">
                  <tr><th className="py-2 pr-4">#</th><th className="pr-4">When</th><th className="pr-4">Who</th><th className="pr-4">Action</th><th className="pr-4">On</th><th>Detail</th></tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.id} className="border-t border-border">
                      <td className="py-1.5 pr-4 tabular-nums text-muted-foreground">{r.id}</td>
                      <td className="pr-4 tabular-nums whitespace-nowrap">{r.at}</td>
                      <td className="pr-4">{r.actor}</td>
                      <td className="pr-4 font-medium">{r.action}</td>
                      <td className="pr-4 font-mono text-sm">{r.entity}</td>
                      <td className="text-sm text-muted-foreground">{detail(r.detail)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <Empty>Nothing yet.</Empty>}
        </Async>
      </Panel>
    </>
  );
}
