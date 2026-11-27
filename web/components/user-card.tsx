"use client";
import { useRouter } from "next/navigation";
import { LogOut } from "@/components/icons";
import { api } from "@/lib/api";
import { ROLE_LABEL, useUser } from "@/lib/auth";
import { ThemeToggle } from "./theme-toggle";

const initials = (name: string) => name.replace(/\(.*\)/, "").trim().split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();

/** Who is signed in (initials, name, role), then the theme toggle and Log out, at the bottom of the sidebar. */
export function UserCard() {
  const user = useUser();
  const router = useRouter();
  if (!user) return null;
  async function logOut() {
    await api.logout().catch(() => {}); // the cookie is gone either way after the login page
    router.replace("/login");
  }
  return (
    <div className="rounded-xl bg-card p-2.5 ring-1 ring-border group-data-[collapsible=icon]:bg-transparent group-data-[collapsible=icon]:p-0 group-data-[collapsible=icon]:ring-0">
      <div className="flex items-center gap-2.5 group-data-[collapsible=icon]:justify-center">
        <span className="grid size-9 shrink-0 place-items-center rounded-full bg-primary-soft text-sm font-bold text-primary" aria-hidden>{initials(user.display_name)}</span>
        <span className="min-w-0 flex-1 leading-tight group-data-[collapsible=icon]:hidden" data-testid="current-user">
          <span className="block truncate font-semibold">{user.display_name.replace(/\s*\(.*\)/, "")}</span>
          <span className="block text-sm text-muted-foreground">{ROLE_LABEL[user.role] ?? user.role}</span>
        </span>
      </div>
      <div className="mt-2 flex items-center justify-between gap-1 border-t border-border pt-2 group-data-[collapsible=icon]:flex-col group-data-[collapsible=icon]:border-0">
        <ThemeToggle />
        <button type="button" onClick={logOut} aria-label="Log out" title="Log out"
          className="inline-flex h-9 items-center gap-1.5 rounded-lg px-2 text-sm font-semibold text-muted-foreground hover:bg-subtle hover:text-foreground">
          <LogOut size={20} /> <span className="group-data-[collapsible=icon]:hidden">Log out</span>
        </button>
      </div>
    </div>
  );
}
