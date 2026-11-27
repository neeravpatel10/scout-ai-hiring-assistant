"use client";
import { FileSpreadsheet, FileText, RefreshCw } from "lucide-react";
import { ActionButton, Async } from "@/components/action";
import { Badge, Empty, PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

const LINK = "inline-flex items-center gap-2 rounded-lg border border-input bg-card px-3 py-1.5 font-medium text-primary hover:bg-primary-soft";

export default function Export() {
  const jobs = useApi("jobs", api.jobs);
  return (
    <>
      <PageTitle title="Export" sub="One CSV and one Markdown shortlist per job, with no contact details. Write them first, then download.">
        <ActionButton label="Write the shortlists (every open job)" variant="primary" icon={<RefreshCw size={18} aria-hidden />}
          run={async () => `Wrote ${(await api.exportAll()).files.length} files.`} />
      </PageTitle>
      <Panel title="Download">
        <Async q={jobs} what="Loading jobs">
          {(rows) => rows.length ? (
            <ul className="divide-y divide-border">
              {rows.map((j) => (
                <li key={j.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <span className="flex items-center gap-2 font-medium">
                    {j.title} <Badge tone={j.status === "open" ? "green" : "gray"}>{j.status}</Badge>
                    <span className="text-sm font-normal text-muted-foreground">{j.applicants} applicants</span>
                  </span>
                  <span className="flex gap-2">
                    <a className={LINK} href={api.exportUrl(j.id, "csv")} download><FileSpreadsheet size={18} aria-hidden /> CSV</a>
                    <a className={LINK} href={api.exportUrl(j.id, "md")} download><FileText size={18} aria-hidden /> Markdown</a>
                  </span>
                </li>
              ))}
            </ul>
          ) : <Empty>No jobs yet.</Empty>}
        </Async>
      </Panel>
    </>
  );
}
