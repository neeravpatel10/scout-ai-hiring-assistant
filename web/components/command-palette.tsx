"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { toast } from "sonner";
import { Briefcase, Download, Inbox, Moon, ScanSearch, UserRound } from "lucide-react";
import { Command, CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import type { Card, JobRow } from "@/lib/types";
import { message } from "@/lib/use-api";
import { PAGES } from "./sidebar";

export const OPEN_PALETTE = "scout:palette";
type Found = { jobs: JobRow[]; people: Card[] };

/** Ctrl/⌘+K: jump to a page, a job or a candidate (name or id; never a contact detail), or run a quick action. */
export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [found, setFound] = useState<Found>({ jobs: [], people: [] });
  const router = useRouter();
  const { resolvedTheme, setTheme } = useTheme();
  const recruiter = useIsRecruiter();

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); setOpen((o) => !o); }
    };
    const show = () => setOpen(true);
    window.addEventListener("keydown", key);
    window.addEventListener(OPEN_PALETTE, show);
    return () => { window.removeEventListener("keydown", key); window.removeEventListener(OPEN_PALETTE, show); };
  }, []);

  useEffect(() => { // fresh each time it opens: one call for the jobs, one ranking per job (code only, 0 model calls)
    if (!open) return;
    let alive = true;
    api.jobs()
      .then(async (jobs) => {
        const rankings = await Promise.all(jobs.map((j) => api.ranking(j.id)));
        if (alive) setFound({ jobs, people: rankings.flatMap((r) => [...r.ranked, ...r.others]) });
      })
      .catch((e) => toast.error(message(e)));
    return () => { alive = false; };
  }, [open]);
  const go = (href: string) => { setOpen(false); router.push(href); };
  const act = (label: string, run: () => Promise<string>) => async () => {
    setOpen(false);
    toast.promise(run(), { loading: `${label}…`, success: (text) => text, error: (e) => message(e) });
  };

  const actions = [
    { label: "Check inbox now", icon: Inbox, recruiter: true,
      run: act("Checking the inbox", async () => { const w = await api.watcher(); const r = await api.checkInbox(w.source === "gmail" ? "gmail" : "late"); return `${r.new.length} new application(s)`; }) },
    { label: "Screen new applications", icon: ScanSearch, recruiter: true,
      run: act("Screening", async () => { const r = await api.screen(); return `${r.evaluated.length} screened (${r.calls} model calls)`; }) },
    { label: "Export shortlists", icon: Download, recruiter: false,
      run: act("Writing the shortlists", async () => `Wrote ${(await api.exportAll()).files.length} files`) },
    { label: "Toggle dark mode", icon: Moon, recruiter: false,
      run: async () => { setOpen(false); setTheme(resolvedTheme === "dark" ? "light" : "dark"); } },
  ].filter((a) => recruiter || !a.recruiter);

  return (
    <CommandDialog open={open} onOpenChange={setOpen} title="Search and commands" description="Jump to a page, a job or a candidate, or run an action">
      <Command className="text-base">
        <CommandInput placeholder="Search pages, jobs, candidates (name or A-07), actions…" />
        <CommandList className="max-h-[60vh]">
          <CommandEmpty>Nothing matches.</CommandEmpty>
          <CommandGroup heading="Candidates">
            {found.people.map((c) => (
              <CommandItem key={c.app_id} value={`${c.name} ${c.app_id} ${c.role}`} onSelect={() => go(`/applications/${c.app_id}`)}>
                <UserRound aria-hidden /> {c.name} <span className="font-mono text-muted-foreground">{c.app_id}</span>
                <span className="ml-auto text-sm text-muted-foreground">{c.role}{c.score !== null ? ` · ${c.score}%` : ""}</span>
              </CommandItem>
            ))}
          </CommandGroup>
          <CommandGroup heading="Jobs">
            {found.jobs.flatMap((j) => [
              <CommandItem key={j.id} value={`ranking ${j.title} ${j.id}`} onSelect={() => go(`/jobs/${j.id}`)}><Briefcase aria-hidden /> {j.title}: ranking</CommandItem>,
              <CommandItem key={`${j.id}-board`} value={`board ${j.title} ${j.id}`} onSelect={() => go(`/jobs/${j.id}/board`)}><Briefcase aria-hidden /> {j.title}: pipeline board</CommandItem>,
            ])}
          </CommandGroup>
          <CommandGroup heading="Pages">
            {PAGES.filter((p) => recruiter || !p.recruiter).map((p) => (
              <CommandItem key={p.href} value={`page ${p.label}`} onSelect={() => go(p.href)}><p.icon aria-hidden /> {p.label}</CommandItem>
            ))}
          </CommandGroup>
          <CommandGroup heading="Actions">
            {actions.map((a) => (
              <CommandItem key={a.label} value={`action ${a.label}`} onSelect={a.run}><a.icon aria-hidden /> {a.label}</CommandItem>
            ))}
          </CommandGroup>
        </CommandList>
      </Command>
    </CommandDialog>
  );
}
