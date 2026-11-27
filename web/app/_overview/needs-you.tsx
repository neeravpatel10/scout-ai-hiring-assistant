import Link from "next/link";
import { AlertTriangle, ArrowRight, Briefcase, CheckCircle2, MailCheck, RefreshCw, type Icon } from "@/components/icons";
import { Panel } from "@/components/common";
import type { Draft } from "@/lib/types";
import type { JobWithRanking } from "./data";

type Item = { key: string; icon: Icon; tone: string; text: string; href: string; action: string };

/** What needs a person now: drafts to approve, applications code could not read, stale evaluations, empty jobs. */
export function NeedsYou({ rows, pending }: { rows: JobWithRanking[]; pending: Draft[] }) {
  const people = rows.flatMap((r) => r.people);
  const items: Item[] = [
    ...(pending.length ? [{ key: "drafts", icon: MailCheck, tone: "bg-warning-soft text-warning-ink",
      text: `${pending.length} email${pending.length > 1 ? "s" : ""} wait for your approval`, href: "/approvals", action: "Review" }] : []),
    ...people.filter((c) => c.stage === "needs_human").map((c) => ({ key: `h-${c.app_id}`, icon: AlertTriangle, tone: "bg-warning-soft text-warning-ink",
      text: `${c.name} (${c.app_id}) needs a person: ${c.reason ?? c.flags[0] ?? "check the application"}`, href: `/applications/${c.app_id}`, action: "Open" })),
    ...people.filter((c) => c.stale).map((c) => ({ key: `s-${c.app_id}`, icon: RefreshCw, tone: "bg-subtle text-muted-foreground",
      text: `${c.name} (${c.app_id}) was scored on an older version of the job`, href: "/inbox", action: "Re-screen" })),
    ...rows.filter((r) => r.job.status === "open" && !r.people.length).map((r) => ({ key: `j-${r.job.id}`, icon: Briefcase, tone: "bg-subtle text-muted-foreground",
      text: `${r.job.title} has no applicants yet`, href: `/jobs/${r.job.id}`, action: "View job" })),
  ];

  return (
    <Panel title="Needs you" action={items.length ? <span className="rounded-full bg-warning-soft px-2.5 py-0.5 text-sm font-bold text-warning-ink">{items.length}</span> : undefined}>
      {items.length ? (
        <ul className="space-y-3" aria-label="Needs you">
          {items.slice(0, 7).map(({ key, icon: I, tone, text, href, action }) => (
            <li key={key} className="flex items-center gap-3 rounded-xl border border-border p-3">
              <span className={`grid size-9 shrink-0 place-items-center rounded-full ${tone}`} aria-hidden><I size={20} /></span>
              <span className="min-w-0 flex-1 text-sm font-medium">{text}</span>
              <Link href={href} className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-primary px-3 py-1.5 text-sm font-semibold text-primary-foreground hover:bg-primary-hover">
                {action} <ArrowRight size={16} />
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <div className="flex flex-col items-center gap-2 py-6 text-center">
          <span className="grid size-12 place-items-center rounded-full bg-success-soft text-success-ink" aria-hidden><CheckCircle2 size={24} /></span>
          <p className="font-semibold">All clear</p>
          <p className="text-sm text-muted-foreground">No emails to approve and nothing that needs a person.</p>
        </div>
      )}
    </Panel>
  );
}
