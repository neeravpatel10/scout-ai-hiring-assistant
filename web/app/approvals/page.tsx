"use client";
import { useState } from "react";
import { Check, X } from "lucide-react";
import { ActionButton, Async, Flash } from "@/components/action";
import { Badge, Empty, PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

export default function Approvals() {
  const drafts = useApi("drafts:all", () => api.drafts("all"));
  const settings = useApi("settings", api.settings);
  const gmail = settings.data?.send_mode === "gmail";
  const [flash, setFlash] = useState<string>();
  const done = (r?: string) => { setFlash(r); drafts.reload(); };

  return (
    <>
      <PageTitle
        title="Approvals"
        sub={<>Nothing is sent without a click. Send mode: <b>{gmail ? "Gmail (really sends)" : "outbox (saved as files only)"}</b>.</>}
      />
      <Flash text={flash} />
      <Async q={drafts} what="Loading drafts">
        {(all) => {
          const pending = all.filter((d) => d.status === "pending");
          const decided = all.filter((d) => d.status !== "pending");
          return (
            <>
              <Panel title={`Pending (${pending.length})`} className="mb-6">
                {pending.length ? (
                  <ul className="space-y-4" aria-label="Pending drafts">
                    {pending.map((d) => (
                      <li key={d.id} className="rounded-lg border border-border p-4" data-testid={`draft-${d.id}`}>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-sm text-muted-foreground">{d.id}</span>
                          <Badge tone="accent">{d.kind}</Badge>
                          <span>to <b>{d.name}</b> ({d.app_id}, {d.role})</span>
                          <span className="font-mono text-sm">{d.to}</span>
                        </div>
                        <div className="mt-2 font-medium">Subject: {d.subject}</div>
                        <details className="mt-1">
                          <summary className="cursor-pointer text-primary">Read the email</summary>
                          <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-muted/60 p-3 font-sans text-base">{d.body}</pre>
                        </details>
                        <div className="mt-3 flex flex-wrap gap-3">
                          <ActionButton recruiterOnly label="Approve" variant="primary" icon={<Check size={18} aria-hidden />}
                            run={async () => (await api.approve(d.id)).result} onDone={done} />
                          <ActionButton recruiterOnly label="Reject" icon={<X size={18} aria-hidden />}
                            run={async () => (await api.reject(d.id)).result} onDone={done} />
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : <Empty>No drafts wait for approval.</Empty>}
              </Panel>
              <Panel title={`Decided (${decided.length})`}>
                {decided.length ? (
                  <table className="w-full text-left" aria-label="Decided drafts">
                    <thead className="text-sm text-muted-foreground">
                      <tr><th className="py-2 pr-4">Draft</th><th className="pr-4">Kind</th><th className="pr-4">Application</th><th className="pr-4">To</th><th className="pr-4">Status</th><th>Result</th></tr>
                    </thead>
                    <tbody>
                      {decided.map((d) => (
                        <tr key={d.id} className="border-t border-border">
                          <td className="py-2 pr-4 font-mono text-sm">{d.id}</td><td className="pr-4">{d.kind}</td>
                          <td className="pr-4">{d.app_id}</td><td className="pr-4 font-mono text-sm">{d.to}</td>
                          <td className="pr-4"><Badge tone={d.status === "rejected" ? "gray" : "green"}>{d.status}</Badge></td>
                          <td className="text-sm text-muted-foreground">{d.result}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : <Empty>Nothing decided yet.</Empty>}
              </Panel>
            </>
          );
        }}
      </Async>
    </>
  );
}
