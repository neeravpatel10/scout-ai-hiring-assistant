import { buttonClass } from "@/components/action";
import { ROLE_LABEL } from "@/lib/auth";
import type { DemoUser } from "@/lib/types";

const CAN: Record<string, string> = {
  recruiter: "Everything: jobs, screening, stages, approving emails, Gmail settings, erase.",
  hiring_manager: "Read rankings and profiles, compare, add notes, move candidates up to interview. Cannot send emails or change jobs.",
};
const initials = (name: string) => name.replace(/\(.*\)/, "").trim().split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();

/** One click signs in as a demo user (shown only when the API has SCOUT_DEMO_LOGINS=1). */
export function DemoLogins({ users, busy, onPick }: { users: DemoUser[]; busy: boolean; onPick: (u: DemoUser) => void }) {
  return (
    <section aria-labelledby="demo-title">
      <div className="mb-3 flex items-center gap-3">
        <h2 id="demo-title" className="text-lg font-bold">Demo logins</h2>
        <span className="h-px flex-1 bg-border" aria-hidden />
      </div>
      <ul className="grid gap-3 sm:grid-cols-2">
        {users.map((u) => (
          <li key={u.username} className="flex flex-col gap-3 rounded-2xl border border-border bg-card p-4 shadow-[0_1px_2px_rgb(31_36_33/0.04)]">
            <div className="flex items-center gap-3">
              <span className={`grid size-11 shrink-0 place-items-center rounded-full font-bold ${u.role === "recruiter" ? "bg-primary-soft text-primary" : "bg-success-soft text-success-ink"}`} aria-hidden>
                {initials(u.display_name)}
              </span>
              <span className="leading-tight">
                <span className="block font-semibold">{u.display_name.replace(/\s*\(.*\)/, "")}</span>
                <span className="block text-sm text-muted-foreground">{ROLE_LABEL[u.role] ?? u.role} · {u.username}</span>
              </span>
            </div>
            <p className="flex-1 text-sm text-muted-foreground">{u.can ?? CAN[u.role] ?? ""}</p>
            <button type="button" disabled={busy} onClick={() => onPick(u)} className={buttonClass("secondary")}
              aria-label={`Sign in as ${u.display_name} (${ROLE_LABEL[u.role] ?? u.role})`}>
              Sign in
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
