"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Bot, Cpu, LogOut, Mail, Search, UserRound } from "lucide-react";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { OPEN_PALETTE } from "./command-palette";
import { ThemeToggle } from "./theme-toggle";
import { api } from "@/lib/api";
import { ROLE_LABEL, useUser } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { Badge } from "./common";

/** Model ids in words a class reads at a glance; the exact id stays in the tooltip. */
export function modelLabel(id: string): string {
  if (/gemini/i.test(id)) return "Gemini";
  if (/llama|ollama/i.test(id)) return "local Llama";
  if (id === "fake") return "demo (no AI)";
  return id;
}

export const SETTINGS_CHANGED = "scout:settings";

export function Header() {
  const q = useApi("settings", api.settings);
  const { reload } = q;
  useEffect(() => {
    window.addEventListener(SETTINGS_CHANGED, reload);
    return () => window.removeEventListener(SETTINGS_CHANGED, reload);
  }, [reload]);
  const s = q.data;
  const user = useUser();
  const router = useRouter();
  async function logOut() {
    await api.logout().catch(() => {}); // the cookie is gone either way after the login page
    router.replace("/login");
  }

  return (
    <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-border bg-card/95 px-6 py-3 backdrop-blur">
      <div className="flex items-center gap-3">
        <SidebarTrigger className="size-9" aria-label="Collapse or expand the sidebar" />
        <span className="text-lg font-semibold">{s ? `${s.company} hiring` : "Scout"}</span>
      </div>
      <div className="flex flex-wrap items-center gap-2" aria-label="Models and send mode">
        {q.error && <Badge tone="red">API offline</Badge>}
        {s && (
          <>
            <Badge tone="accent" title={`Sample (synthetic) applications are scored by ${s.model}`}>
              <Bot size={15} aria-hidden /> Sample data: {modelLabel(s.model)}
            </Badge>
            <Badge tone="green" title={`Real applicants' resumes never leave this machine: ${s.live_model}`}>
              <Cpu size={15} aria-hidden /> Live resumes: {modelLabel(s.live_model)}
            </Badge>
            <Badge tone={s.send_mode === "gmail" ? "amber" : "gray"} title="Send mode for approved replies (change it in Gmail settings)">
              <Mail size={15} aria-hidden /> {s.send_mode === "gmail" ? "Gmail: really sends" : "Outbox: files only"}
            </Badge>
          </>
        )}
        <button type="button" onClick={() => window.dispatchEvent(new Event(OPEN_PALETTE))}
          className="ml-1 inline-flex h-9 items-center gap-2 rounded-lg border border-input px-2.5 text-sm text-muted-foreground hover:bg-muted"
          aria-label="Search and commands (Ctrl+K)" title="Search and commands (Ctrl+K)">
          <Search size={16} aria-hidden />
          <kbd className="rounded border border-border bg-muted px-1.5 font-mono text-xs">Ctrl K</kbd>
        </button>
        <ThemeToggle />
        {user && (
          <span className="ml-1 flex items-center gap-3 border-l border-border pl-4">
            <span className="flex items-center gap-2" data-testid="current-user">
              <UserRound size={20} className="text-muted-foreground" aria-hidden />
              <span className="leading-tight">
                <span className="block font-semibold">{user.display_name}</span>
                <span className="block text-sm text-muted-foreground">{ROLE_LABEL[user.role] ?? user.role}</span>
              </span>
            </span>
            <button type="button" onClick={logOut} aria-label="Log out" title="Log out"
              className="inline-flex size-9 items-center justify-center rounded-lg border border-input hover:bg-muted">
              <LogOut size={16} aria-hidden />
            </button>
          </span>
        )}
      </div>
    </header>
  );
}
