"use client";
import { useState } from "react";
import { CheckCircle2, Circle, ExternalLink, Upload } from "@/components/icons";
import { ActionButton, Async } from "@/components/action";
import { SETTINGS_CHANGED } from "@/components/header";
import { PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { SendToggle } from "./send-toggle";
import { TokenCard } from "./token-card";

function Tick({ done }: { done: boolean | null }) {
  return done ? <CheckCircle2 size={20} className="shrink-0 text-success-ink" aria-label="done" /> : <Circle size={20} className="shrink-0 text-muted-foreground" aria-hidden />;
}

export default function GmailSettings() {
  const q = useApi("gmail", api.gmailStatus);
  const [file, setFile] = useState<File | null>(null);
  const recruiter = useIsRecruiter();
  return (
    <>
      <PageTitle title="Gmail connection" sub="Set up, connect and check Gmail without a terminal. Keys are never shown." />
      {!recruiter && <p className="mb-6 rounded-lg border border-border bg-card px-4 py-3 text-muted-foreground">Gmail settings are recruiter only: you can see the status, not change it.</p>}
      <Async q={q} what="Loading the Gmail status">
        {(s) => (
          <div className="space-y-6">
            <Panel title="1. Set up Google Cloud (once, about 10 minutes)">
              <ol className="space-y-2">
                {s.steps.map((step, i) => (
                  <li key={step.url} className="flex items-start gap-3">
                    <Tick done={i === s.steps.length - 1 ? s.credentials : null} />
                    <span><b>Step {i + 1}.</b>{" "}
                      <a href={step.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary hover:underline">
                        {step.what} <ExternalLink size={14} aria-label="(opens a new tab)" />
                      </a>
                    </span>
                  </li>
                ))}
                <li className="flex items-start gap-3"><Tick done={!!s.read} /><span><b>Step {s.steps.length + 1}.</b> Connect Gmail (read), below</span></li>
                <li className="flex items-start gap-3"><Tick done={!!s.send} /><span><b>Step {s.steps.length + 2}.</b> Allow sending replies, below (optional)</span></li>
              </ol>
            </Panel>
            <Panel title="2. Upload credentials.json">
              {s.credentials && <p className="mb-3 font-medium text-success-ink">credentials.json is saved (a Desktop-app client). Upload again to replace it.</p>}
              <div className="flex flex-wrap items-start gap-3">
                <label className="sr-only" htmlFor="creds">credentials.json</label>
                <input id="creds" type="file" accept=".json,application/json" className="rounded-lg border border-input bg-card px-3 py-2"
                  onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
                <ActionButton recruiterOnly label="Save credentials.json" variant="primary" icon={<Upload size={18} aria-hidden />} disabled={!file}
                  run={async () => { await api.gmailCredentials(file!); return "Saved. Next: Connect Gmail (read)."; }} onDone={q.reload} />
              </div>
            </Panel>
            <section>
              <h2 className="mb-3 text-xl font-semibold">3. Connect</h2>
              <div className="grid gap-6 lg:grid-cols-2">
                <TokenCard kind="read" s={s} onDone={q.reload} />
                <TokenCard kind="send" s={s} onDone={q.reload} />
              </div>
            </section>
            <Panel title="4. Check and send">
              <div className="mb-5">
                <ActionButton recruiterOnly label="Check inbox now" disabled={!s.read}
                  run={async () => `${(await api.gmailCheck()).new.length} new application(s).`} />
              </div>
              <SendToggle onChange={() => window.dispatchEvent(new Event(SETTINGS_CHANGED))} />
            </Panel>
          </div>
        )}
      </Async>
    </>
  );
}
