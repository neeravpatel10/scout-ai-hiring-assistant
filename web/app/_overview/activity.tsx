import Link from "next/link";
import { ArrowRight, Briefcase, CheckCircle2, Clock, Cpu, Document, Key, LogIn, Mail, Pencil, Scale, Trash, UserPlus, type Icon } from "@/components/icons";
import { Empty, LiveBadge, Panel } from "@/components/common";
import type { AuditRow } from "@/lib/types";

const ICONS: [RegExp, Icon][] = [
  [/erase/, Trash], [/stage/, ArrowRight], [/note/, Pencil], [/email|draft|gmail/, Mail], [/job/, Briefcase],
  [/login/, LogIn], [/template/, Document], [/key/, Key], [/model|optin/, Cpu], [/bias/, Scale],
  [/evaluat|screen/, CheckCircle2], [/upload|received|intake|new/, UserPlus],
];
const iconOf = (action: string) => ICONS.find(([re]) => re.test(action))?.[1] ?? Clock;
const words = (action: string) => action.replace(/_/g, " ");

/** The audit log as a timeline: who, what, when; an arrival from a real applicant is coral (LIVE). */
export function Activity({ rows, live }: { rows: AuditRow[]; live: Set<string> }) {
  return (
    <Panel title="Recent activity" action={<Link href="/audit" className="font-semibold text-primary hover:underline">View audit log</Link>}>
      {rows.length ? (
        <ol className="relative space-y-4 border-l-2 border-border pl-6" aria-label="Recent activity">
          {rows.map((r) => {
            const I = iconOf(r.action);
            const app = r.entity.startsWith("app:") ? r.entity.slice(4) : null;
            const isLive = !!app && live.has(app);
            return (
              <li key={r.id} className="relative">
                <span className={`absolute -left-[2.35rem] grid size-7 place-items-center rounded-full ring-4 ring-card ${isLive ? "bg-live-soft text-live" : "bg-primary-soft text-primary"}`} aria-hidden>
                  <I size={16} />
                </span>
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span className="font-semibold">{r.actor}</span>
                  <span>{words(r.action)}</span>
                  {app ? <Link href={`/applications/${app}`} className="font-mono text-sm text-primary hover:underline">{app}</Link>
                       : <span className="font-mono text-sm text-muted-foreground">{r.entity}</span>}
                  {isLive && <LiveBadge />}
                </div>
                <time className="text-sm text-muted-foreground tabular-nums">{r.at.replace("T", " ").slice(0, 16)}</time>
              </li>
            );
          })}
        </ol>
      ) : <Empty icon={Clock}>Nothing has happened yet.</Empty>}
    </Panel>
  );
}
