import Link from "next/link";
import { ArrowRight } from "@/components/icons";
import { Empty, Panel } from "@/components/common";
import { STAGE_COLOR } from "@/components/funnel";
import { STAGES } from "@/lib/use-api";
import type { JobWithRanking } from "./data";

/** One stacked bar per job (the teal stage ramp), every stage named with its count; each row opens the board. */
export function PipelineAcrossJobs({ rows }: { rows: JobWithRanking[] }) {
  return (
    <Panel title="Pipeline across jobs" action={<Link href="/jobs" className="font-semibold text-primary hover:underline">All jobs</Link>}>
      {rows.length ? (
        <ul className="space-y-5">
          {rows.map(({ job, people }) => {
            const counts = STAGES.map((s) => [s, people.filter((c) => c.stage === s).length] as const).filter(([, n]) => n);
            return (
              <li key={job.id}>
                <div className="mb-1.5 flex items-baseline justify-between gap-3">
                  <Link href={`/jobs/${job.id}/board`} className="group inline-flex items-center gap-1 font-semibold hover:text-primary">
                    {job.title} <ArrowRight size={16} className="opacity-0 transition group-hover:opacity-100" />
                  </Link>
                  <span className="text-sm text-muted-foreground tabular-nums">{people.length} applicants</span>
                </div>
                <div className="flex h-3 overflow-hidden rounded-full bg-subtle" aria-hidden>
                  {counts.map(([s, n]) => <div key={s} className={STAGE_COLOR[s]} style={{ width: `${(n / Math.max(1, people.length)) * 100}%` }} />)}
                </div>
                <ul className="mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-sm text-muted-foreground" aria-label={`${job.title}: people per stage`}>
                  {counts.map(([s, n]) => (
                    <li key={s} className="flex items-center gap-1">
                      <span className={`inline-block size-2.5 rounded-full ${STAGE_COLOR[s]}`} aria-hidden />
                      {s.replace("_", " ")} <b className="text-foreground tabular-nums">{n}</b>
                    </li>
                  ))}
                  {!counts.length && <li>Nobody yet</li>}
                </ul>
              </li>
            );
          })}
        </ul>
      ) : <Empty>No jobs yet. <Link className="font-semibold text-primary underline" href="/jobs/new">Add one</Link>.</Empty>}
    </Panel>
  );
}
