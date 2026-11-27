"use client";
import { Briefcase, MailCheck, Radar, Users } from "@/components/icons";
import { Async } from "@/components/action";
import { Loading, Stat } from "@/components/common";
import { Activity } from "./_overview/activity";
import { useOverview } from "./_overview/data";
import { Greeting } from "./_overview/greeting";
import { JobCards } from "./_overview/job-cards";
import { NeedsYou } from "./_overview/needs-you";
import { PipelineAcrossJobs } from "./_overview/pipeline";

/** The Overview: a greeting, four KPIs, the pipeline across jobs + job cards, what needs you, and recent activity. */
export default function Overview() {
  const { jobs, pending, watcher, audit } = useOverview();
  const rows = jobs.data ?? [];
  const people = rows.flatMap((r) => r.people);
  const waiting = pending.data?.length ?? 0;
  const human = people.filter((c) => c.stage === "needs_human").length;
  // "today" = applications Scout took in since local midnight (received_at is the API's local ISO time)
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  const arrivals = people.filter((c) => c.received_at?.startsWith(today)).length;
  const summary = jobs.data && pending.data
    ? [`${waiting} email${waiting === 1 ? "" : "s"} wait${waiting === 1 ? "s" : ""} for your approval`,
       `${human} application${human === 1 ? "" : "s"} need${human === 1 ? "s" : ""} a person`].join(" · ")
    : "Loading today's summary…";

  return (
    <>
      <Greeting summary={summary} />
      <div className="mb-7 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Open jobs" icon={<Briefcase size={24} />} value={jobs.data?.filter((r) => r.job.status === "open").length}
          hint={`${rows.length} in all`} />
        <Stat label="Applicants" icon={<Users size={24} />} value={jobs.data ? people.length : undefined}
          hint={arrivals ? `+${arrivals} today` : "no new arrivals today"} tone="green" />
        <Stat label="Waiting for approval" icon={<MailCheck size={24} />} value={pending.data?.length}
          hint={waiting ? "emails need a click" : "nothing waits"} tone={waiting ? "amber" : "gray"} />
        <Stat label="Live watcher" icon={<Radar size={24} />} value={watcher.data ? (watcher.data.live ? "On" : "Off") : undefined}
          hint={watcher.data?.last_check ? `last check ${watcher.data.last_check}` : "no check yet"} tone={watcher.data?.live ? "green" : "gray"} />
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          <Async q={jobs} what="Loading the pipeline">{(r) => <PipelineAcrossJobs rows={r} />}</Async>
          <Async q={jobs} what="Loading the jobs">{(r) => <JobCards rows={r} />}</Async>
        </div>
        <div className="space-y-6">
          {jobs.data && pending.data ? <NeedsYou rows={rows} pending={pending.data} /> : <Loading what="Loading what needs you" />}
          <Async q={audit} what="Loading recent activity">{(a) => <Activity rows={a} live={new Set(people.filter((c) => c.live).map((c) => c.app_id))} />}</Async>
        </div>
      </div>
    </>
  );
}
