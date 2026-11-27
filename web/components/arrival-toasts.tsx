"use client";
import { useEffect, useRef } from "react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { modelLabel } from "./header";

/** A toast for each new watcher event while the app is open: "New application A-24 scored by local Llama". */
export function ArrivalToasts() {
  const watcher = useApi("watcher", api.watcher, 5000);
  const settings = useApi("settings", api.settings).data;
  const seen = useRef<Set<string> | null>(null); // the events already on screen when the page opened are not news

  useEffect(() => {
    const events = watcher.data?.events;
    if (!events) return;
    const ids = events.map((e) => `${e.at}|${e.kind}|${e.app_id}`);
    if (seen.current === null) { seen.current = new Set(ids); return; }
    events.forEach((e, i) => {
      if (seen.current!.has(ids[i])) return;
      seen.current!.add(ids[i]);
      // shortcut: the event doesn't say which model scored it; live arrivals (Gmail/upload) use the live slot
      const model = settings ? modelLabel(watcher.data?.source === "gmail" ? settings.live_model : settings.model) : "the model";
      if (e.kind === "evaluated") toast.success(`New application ${e.app_id} scored by ${model}`);
      else if (e.kind === "needs_human") toast.warning(`${e.app_id} needs a person: ${e.text}`);
      else if (e.kind === "error") toast.error(`${e.app_id ?? "Check"}: ${e.text}`);
    });
  }, [watcher.data, settings]);
  return null;
}
