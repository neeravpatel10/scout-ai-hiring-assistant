"use client";
import { useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bot, ChevronRight, Cpu, Mail, Search } from "@/components/icons";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { OPEN_PALETTE } from "./command-palette";
import { Badge } from "./common";
import { PAGES } from "./sidebar";

/** Model ids in words a class reads at a glance; the exact id stays in the tooltip. */
export function modelLabel(id: string): string {
  if (/gemini/i.test(id)) return "Gemini";
  if (/llama|ollama/i.test(id)) return "local Llama";
  if (id === "fake") return "demo (no AI)";
  return id;
}

export const SETTINGS_CHANGED = "scout:settings";
const WORDS: Record<string, string> = { new: "New job", board: "Board", applications: "Candidates", settings: "Settings" };

/** "Jobs › Data Analyst › Board": every segment links back up; a job id is shown as the job's title. */
function Breadcrumb() {
  const parts = usePathname().split("/").filter(Boolean);
  const jobs = useApi("jobs", api.jobs);
  const titles = new Map((jobs.data ?? []).map((r) => [r.id, r.title]));
  const crumbs = parts.map((p, i) => {
    const href = "/" + parts.slice(0, i + 1).join("/");
    const page = PAGES.some((x) => x.href === href) || /^\/jobs\/[^/]+$/.test(href); // only real routes link (no 404 prefetch)
    const id = decodeURIComponent(p);
    const label = PAGES.find((x) => x.href === href)?.label ?? WORDS[p]
      ?? (parts[i - 1] === "jobs" ? titles.get(id) ?? id : id);
    return { href, page, label };
  });
  return (
    <nav aria-label="Breadcrumb" className="min-w-0">
      <ol className="flex items-center gap-1.5 truncate text-sm">
        <li><Link href="/" className="font-semibold text-muted-foreground hover:text-foreground">Overview</Link></li>
        {crumbs.map((c, i) => (
          <li key={c.href} className="flex items-center gap-1.5">
            <ChevronRight size={16} className="text-muted-foreground" />
            {i === crumbs.length - 1
              ? <span aria-current="page" className="font-semibold">{c.label}</span>
              : c.page ? <Link href={c.href} className="text-muted-foreground hover:text-foreground">{c.label}</Link>
              : <span className="text-muted-foreground">{c.label}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}

/** The slim top bar: breadcrumb, a search field that opens Ctrl+K, and the models + send mode as small pills. */
export function Header() {
  const q = useApi("settings", api.settings);
  const { reload } = q;
  useEffect(() => {
    window.addEventListener(SETTINGS_CHANGED, reload);
    return () => window.removeEventListener(SETTINGS_CHANGED, reload);
  }, [reload]);
  const s = q.data;

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-4 border-b border-border bg-background/90 px-6 backdrop-blur">
      <SidebarTrigger className="size-9 text-muted-foreground" aria-label="Collapse or expand the sidebar" />
      <Breadcrumb />
      <button type="button" onClick={() => window.dispatchEvent(new Event(OPEN_PALETTE))}
        className="ml-auto flex h-10 w-72 items-center gap-2 rounded-xl border border-input bg-card px-3 text-left text-muted-foreground hover:border-primary"
        aria-label="Search and commands (Ctrl+K)" title="Search and commands (Ctrl+K)">
        <Search size={20} />
        <span className="flex-1 truncate">Search candidates, jobs…</span>
        <kbd className="rounded-md border border-border bg-subtle px-1.5 font-mono text-xs">Ctrl K</kbd>
      </button>
      <div className="flex shrink-0 items-center gap-1.5" aria-label="Models and send mode">
        {q.error && <Badge tone="red">API offline</Badge>}
        {s && (
          <>
            <Badge tone="accent" title={`Sample (synthetic) applications are scored by ${s.model}`}>
              <Bot size={16} /> Sample: {modelLabel(s.model)}
            </Badge>
            <Badge tone="green" title={`Real applicants' resumes never leave this machine: ${s.live_model}`}>
              <Cpu size={16} /> Live: {modelLabel(s.live_model)}
            </Badge>
            <Badge tone={s.send_mode === "gmail" ? "amber" : "gray"} title="Send mode for approved replies (change it in Gmail settings)">
              <Mail size={16} /> {s.send_mode === "gmail" ? "Gmail sends" : "Outbox"}
            </Badge>
          </>
        )}
      </div>
    </header>
  );
}
