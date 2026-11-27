import Link from "next/link";
import { Briefcase, MapPin } from "@/components/icons";
import { Badge } from "@/components/common";
import type { JobWithRanking } from "./data";

/** A card per job: where, status, how many applied, who leads (code's rank 1) and a link to the ranking. */
export function JobCards({ rows }: { rows: JobWithRanking[] }) {
  return (
    <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3" aria-label="Jobs">
      {rows.map(({ job, ranking, people }) => {
        const top = ranking.ranked[0];
        return (
          <li key={job.id} className="flex flex-col rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(31_36_33/0.04)]">
            <div className="mb-2 flex items-start justify-between gap-2">
              <span className="grid size-10 place-items-center rounded-xl bg-primary-soft text-primary" aria-hidden><Briefcase size={20} /></span>
              <Badge tone={job.status === "open" ? "green" : "gray"}>{job.status}</Badge>
            </div>
            <h3 className="text-lg font-bold leading-snug">{job.title}</h3>
            <p className="flex items-center gap-1 text-sm text-muted-foreground"><MapPin size={16} /> {job.location || "–"} · {job.workplace_type}</p>
            <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
              <div><dt className="text-muted-foreground">Applicants</dt><dd className="text-xl font-bold tabular-nums">{people.length}</dd></div>
              <div><dt className="text-muted-foreground">Top Match</dt><dd className="text-xl font-bold tabular-nums">{top?.score != null ? `${top.score}%` : "–"}</dd></div>
            </dl>
            <p className="mt-2 min-h-6 truncate text-sm">{top ? <>Leading: <b>{top.name}</b> <span className="text-muted-foreground">({top.app_id})</span></> : <span className="text-muted-foreground">Nobody ranked yet</span>}</p>
            <Link href={`/jobs/${job.id}`} className="mt-4 inline-flex items-center justify-center rounded-xl border border-input px-3 py-2 font-semibold text-primary hover:bg-primary-soft">
              View ranking
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
