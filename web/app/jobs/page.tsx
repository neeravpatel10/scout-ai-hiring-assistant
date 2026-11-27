"use client";
import Link from "next/link";
import { Plus } from "lucide-react";
import { ActionButton, Async, buttonClass } from "@/components/action";
import { Badge, Empty, PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import { useApi } from "@/lib/use-api";

export default function Jobs() {
  const jobs = useApi("jobs", api.jobs);
  const recruiter = useIsRecruiter();
  return (
    <>
      <PageTitle title="Jobs" sub="A closed job takes no new applications. Reopen it any time.">
        {recruiter && <Link href="/jobs/new" className={buttonClass("primary")}><Plus size={18} aria-hidden /> Add a job</Link>}
      </PageTitle>
      <Panel>
        <Async q={jobs} what="Loading jobs">
          {(rows) => rows.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="text-sm text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-4">Job</th><th className="pr-4">Status</th><th className="pr-4 text-right">Version</th>
                    <th className="pr-4 text-right">Must-haves</th><th className="pr-4 text-right">Nice-to-haves</th>
                    <th className="pr-4 text-right">Applicants</th><th className="pr-4">Confirmed</th><th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((j) => (
                    <tr key={j.id} className="border-t border-border">
                      <td className="py-3 pr-4">
                        <Link href={`/jobs/${j.id}`} className="font-medium text-primary hover:underline">{j.title}</Link>
                        <div className="font-mono text-sm text-muted-foreground">{j.id}</div>
                      </td>
                      <td className="pr-4"><Badge tone={j.status === "open" ? "green" : "gray"}>{j.status}</Badge></td>
                      <td className="pr-4 text-right tabular-nums">v{j.version}</td>
                      <td className="pr-4 text-right tabular-nums">{j.must_count}</td>
                      <td className="pr-4 text-right tabular-nums">{j.nice_count}</td>
                      <td className="pr-4 text-right tabular-nums">{j.applicants}</td>
                      <td className="pr-4 text-sm text-muted-foreground">{j.confirmed_at ? j.confirmed_at.slice(0, 16).replace("T", " ") : "seed job"}</td>
                      <td className="py-2">
                        {j.status === "open" ? (
                          <ActionButton recruiterOnly label="Close" run={() => api.closeJob(j.id).then(() => {})} onDone={jobs.reload} />
                        ) : (
                          <ActionButton recruiterOnly label="Reopen" run={() => api.reopenJob(j.id).then(() => {})} onDone={jobs.reload} />
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <Empty>No jobs yet.</Empty>}
        </Async>
      </Panel>
    </>
  );
}
