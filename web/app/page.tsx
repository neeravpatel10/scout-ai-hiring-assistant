"use client";
import Link from "next/link";
import { ArrowRight, Briefcase, MailCheck, Radar, Users } from "lucide-react";
import { Async } from "@/components/action";
import { FunnelBar } from "@/components/funnel";
import { modelLabel } from "@/components/header";
import { Badge, Empty, PageTitle, Panel, Stat } from "@/components/common";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

export default function Overview() {
  const jobs = useApi("jobs", api.jobs);
  const pending = useApi("drafts:pending", () => api.drafts("pending"));
  const watcher = useApi("watcher", api.watcher, 5000);
  const settings = useApi("settings", api.settings);
  const open = jobs.data?.filter((j) => j.status === "open");

  return (
    <>
      <PageTitle title="Overview" sub="Every job, who applied, and what waits for a person." />
      <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Open jobs" value={open?.length} icon={<Briefcase size={20} />} />
        <Stat label="Applicants (all jobs)" value={jobs.data?.reduce((a, j) => a + j.applicants, 0)} icon={<Users size={20} />} />
        <Stat label="Emails waiting for approval" value={pending.data?.length} icon={<MailCheck size={20} />} />
        <Stat
          label="Live watcher"
          icon={<Radar size={20} />}
          value={watcher.data ? (watcher.data.live ? "On" : "Off") : undefined}
          hint={watcher.data?.last_check ? `last check ${watcher.data.last_check}` : "no check yet"}
        />
      </div>

      <Panel title="Jobs" action={<Link href="/jobs" className="text-primary hover:underline">Manage jobs</Link>} className="mb-6">
        <Async q={jobs} what="Loading jobs">
          {(rows) => rows.length ? (
            <table className="w-full text-left">
              <thead className="text-sm text-muted-foreground">
                <tr><th className="py-2 pr-4">Job</th><th className="pr-4">Status</th><th className="pr-4 text-right">Applicants</th><th className="pl-4">Pipeline</th></tr>
              </thead>
              <tbody>
                {rows.map((j) => (
                  <tr key={j.id} className="border-t border-border align-top">
                    <td className="py-3 pr-4">
                      <Link href={`/jobs/${j.id}`} className="font-medium text-primary hover:underline">{j.title}</Link>
                      <div className="text-sm text-muted-foreground">{j.location || "–"} · {j.workplace_type}</div>
                    </td>
                    <td className="py-3 pr-4"><Badge tone={j.status === "open" ? "green" : "gray"}>{j.status}</Badge></td>
                    <td className="py-3 pr-4 text-right text-xl font-semibold tabular-nums">{j.applicants}</td>
                    <td className="py-3 pl-4"><FunnelBar jobId={j.id} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <Empty>No jobs yet. <Link className="text-primary underline" href="/jobs/new">Add one</Link>.</Empty>}
        </Async>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Waiting for approval" action={<Link href="/approvals" className="inline-flex items-center gap-1 text-primary hover:underline">Approvals <ArrowRight size={16} aria-hidden /></Link>}>
          <Async q={pending} what="Loading drafts">
            {(drafts) => drafts.length ? (
              <ul className="divide-y divide-border">
                {drafts.slice(0, 6).map((d) => (
                  <li key={d.id} className="flex items-center justify-between gap-3 py-2">
                    <span><b>{d.kind}</b> to {d.name} <span className="text-muted-foreground">({d.app_id})</span></span>
                    <span className="font-mono text-sm text-muted-foreground">{d.to}</span>
                  </li>
                ))}
              </ul>
            ) : <Empty>Nothing waits. Every email needs a click before it goes out.</Empty>}
          </Async>
        </Panel>
        <Panel title="Models and sending">
          <Async q={settings} what="Loading settings">
            {(s) => (
              <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3">
                <dt className="text-muted-foreground">Sample data</dt><dd>{modelLabel(s.model)} <span className="text-sm text-muted-foreground">({s.model})</span></dd>
                <dt className="text-muted-foreground">Live resumes</dt><dd>{modelLabel(s.live_model)} <span className="text-sm text-muted-foreground">({s.live_model}, never leaves this machine)</span></dd>
                <dt className="text-muted-foreground">Send mode</dt><dd>{s.send_mode === "gmail" ? "Gmail: approved replies are really sent" : "Outbox: approved replies are saved as files only"}</dd>
                <dt className="text-muted-foreground">Blind screening</dt><dd>{s.blind ? "On: the model sees an id, never the name" : "Off"}</dd>
                <dt className="text-muted-foreground">Watcher interval</dt><dd>every {s.poll_seconds} s, emails tagged {s.tag}</dd>
              </dl>
            )}
          </Async>
        </Panel>
      </div>
    </>
  );
}
