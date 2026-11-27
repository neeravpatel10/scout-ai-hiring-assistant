"use client";
import { api } from "@/lib/api";
import type { Card, JobRow, Ranking } from "@/lib/types";
import { useApi } from "@/lib/use-api";

export type JobWithRanking = { job: JobRow; ranking: Ranking; people: Card[] };

/** Everything the Overview shows, in one place: jobs + each ranking (code only, 0 model calls), drafts, watcher, audit. */
export function useOverview() {
  const jobs = useApi("overview-jobs", async (): Promise<JobWithRanking[]> => {
    const list = await api.jobs();
    const rankings = await Promise.all(list.map((j) => api.ranking(j.id)));
    return list.map((job, i) => ({ job, ranking: rankings[i], people: [...rankings[i].ranked, ...rankings[i].others] }));
  });
  const pending = useApi("drafts:pending", () => api.drafts("pending"));
  const watcher = useApi("watcher", api.watcher, 5000);
  const audit = useApi("audit:recent", () => api.audit(8));
  return { jobs, pending, watcher, audit };
}
