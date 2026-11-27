"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Bot, Cpu, LogOut, Mail, UserRound } from "lucide-react";
import { api } from "@/lib/api";
import { ROLE_LABEL, useUser } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { Badge } from "./ui";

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
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-white px-8 py-3">
      <div className="text-lg font-semibold">{s ? `${s.company} hiring` : "Scout"}</div>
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
        {user && (
          <span className="ml-2 flex items-center gap-3 border-l border-line pl-4">
            <span className="flex items-center gap-2" data-testid="current-user">
              <UserRound size={20} className="text-muted" aria-hidden />
              <span className="leading-tight">
                <span className="block font-semibold">{user.display_name}</span>
                <span className="block text-sm text-muted">{ROLE_LABEL[user.role] ?? user.role}</span>
              </span>
            </span>
            <button type="button" onClick={logOut} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-50">
              <LogOut size={16} aria-hidden /> Log out
            </button>
          </span>
        )}
      </div>
    </header>
  );
}
