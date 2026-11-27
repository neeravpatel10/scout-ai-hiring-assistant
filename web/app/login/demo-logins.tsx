import { BriefcaseBusiness, UserCheck } from "lucide-react";
import { ROLE_LABEL } from "@/lib/auth";
import type { DemoUser } from "@/lib/types";

const CAN: Record<string, string> = {
  recruiter: "Everything: jobs, screening, stages, approving emails, Gmail settings, erase.",
  hiring_manager: "Read rankings and profiles, compare, add notes, move candidates up to interview. Cannot send emails or change jobs.",
};

/** One click signs in as a demo user (shown only when the API has SCOUT_DEMO_LOGINS=1). */
export function DemoLogins({ users, busy, onPick }: { users: DemoUser[]; busy: boolean; onPick: (u: DemoUser) => void }) {
  return (
    <section className="self-start rounded-xl bg-card p-6 shadow-md ring-1 ring-foreground/10" aria-labelledby="demo-title">
      <h2 id="demo-title" className="text-xl font-semibold">Demo logins</h2>
      <p className="mb-4 text-muted-foreground">A local demo with sample data: pick a person to sign in as.</p>
      <ul className="space-y-3">
        {users.map((u) => {
          const Icon = u.role === "recruiter" ? UserCheck : BriefcaseBusiness;
          return (
            <li key={u.username}>
              <button type="button" disabled={busy} onClick={() => onPick(u)}
                aria-label={`Sign in as ${u.display_name} (${ROLE_LABEL[u.role] ?? u.role})`}
                className="flex w-full items-start gap-4 rounded-xl border border-border p-4 text-left transition hover:border-primary hover:bg-primary-soft disabled:opacity-50">
                <Icon size={28} className="mt-1 shrink-0 text-primary" aria-hidden />
                <span>
                  <span className="block text-lg font-semibold">{u.display_name}</span>
                  <span className="block text-sm font-medium text-primary">{ROLE_LABEL[u.role] ?? u.role} · {u.username}</span>
                  <span className="mt-1 block text-muted-foreground">{u.can ?? CAN[u.role] ?? ""}</span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
