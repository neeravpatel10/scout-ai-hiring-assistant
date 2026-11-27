"use client";
import { useState } from "react";
import { Async } from "@/components/action";
import { PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { Editor } from "./editor";

const ABOUT: Record<string, string> = {
  invite: "an interview invitation", reject: "a rejection", resend: "a request to resend an unreadable resume",
  ack: "the acknowledgement every live applicant gets (with the privacy notice)",
};

/** Settings → Email templates (recruiter only). Every reply Scout drafts starts from one of these. */
export default function Templates() {
  const recruiter = useIsRecruiter();
  const q = useApi("templates", api.templates);
  const [kind, setKind] = useState("invite");
  if (!recruiter) return <><PageTitle title="Email templates" /><Panel>Email templates are recruiter only.</Panel></>;

  return (
    <>
      <PageTitle title="Email templates" sub="Every email Scout drafts starts from one of these. A person still approves each one." />
      <Async q={q} what="Loading the templates">
        {(list) => {
          const t = list.find((x) => x.kind === kind) ?? list[0];
          return (
            <>
              <div role="tablist" aria-label="Templates" className="mb-4 inline-flex flex-wrap gap-1 rounded-lg bg-muted p-1">
                {list.map((x) => (
                  <button key={x.kind} role="tab" type="button" aria-selected={x.kind === t.kind} onClick={() => setKind(x.kind)}
                    className={`rounded-md px-4 py-1.5 font-medium ${x.kind === t.kind ? "bg-card shadow-sm" : "text-muted-foreground hover:text-foreground"}`}>
                    {x.kind}
                  </button>
                ))}
              </div>
              <p className="mb-4 text-muted-foreground">The <b className="text-foreground">{t.kind}</b> template: {ABOUT[t.kind] ?? t.kind}.</p>
              {/* a save or a reset remounts the editor with the server's text */}
              <Editor key={`${t.kind}:${t.subject}:${t.body}`} t={t} onSaved={q.reload} />
            </>
          );
        }}
      </Async>
    </>
  );
}
