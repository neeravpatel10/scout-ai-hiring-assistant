"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, Sparkles } from "@/components/icons";
import { ActionButton } from "@/components/action";
import { PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import type { DraftResult, Requirement } from "@/lib/types";
import { ReqTable } from "./req-table";

const FIELD = "w-full rounded-lg border border-input bg-card px-3 py-2";

/** Paste or upload a JD -> 1 model call drafts it -> code flags problems -> a person edits -> Confirm.
 *  Nothing the model drafted is used before Confirm. */
export default function NewJob() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<DraftResult>();
  const [title, setTitle] = useState("");
  const [rows, setRows] = useState<Requirement[]>([]);
  const [round, setRound] = useState(0); // a new draft remounts the table (its synonym inputs are uncontrolled)

  async function draft() {
    const r = await api.draftJob(file ?? text);
    setResult(r);
    setTitle(r.draft.title);
    setRows(r.draft.requirements);
    setRound((n) => n + 1);
  }
  const reqIds = new Set(rows.map((r) => r.id));
  const jobFlags = result?.flags.filter((f) => !f.req_id || !reqIds.has(f.req_id)) ?? [];

  return (
    <>
      <PageTitle title="Add a job" sub="The model drafts the requirements from the job description. You check, edit and confirm them." />
      <Panel title="1. The job description" className="mb-6">
        <label className="mb-1 block text-sm font-medium" htmlFor="jd">Paste it</label>
        <textarea id="jd" className={FIELD} rows={7} value={text} onChange={(e) => setText(e.target.value)} />
        <label className="mt-3 mb-1 block text-sm font-medium" htmlFor="jdfile">…or upload it (PDF, Word, .txt, .md)</label>
        <input id="jdfile" type="file" accept=".pdf,.docx,.txt,.md" className={`${FIELD} mb-4`} onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <ActionButton recruiterOnly label="Draft the job (1 model call)" variant="primary" icon={<Sparkles size={18} aria-hidden />}
          disabled={!text.trim() && !file} run={draft} />
      </Panel>

      {result && (
        <Panel title="2. Check and edit" className="mb-6">
          {jobFlags.map((f) => (
            <p key={f.message} className="mb-2 flex items-center gap-2 rounded-lg bg-warning-soft px-3 py-2 text-warning-ink">
              <AlertTriangle size={18} aria-hidden /> {f.req_id ? `${f.req_id}: ` : ""}{f.level}: {f.message}
            </p>
          ))}
          <label className="mb-1 block text-sm font-medium" htmlFor="title">Title</label>
          <input id="title" className={`${FIELD} mb-4 max-w-xl`} value={title} onChange={(e) => setTitle(e.target.value)} />
          <p className="mb-2 text-muted-foreground"><b>Must</b> ticked = a gate: a candidate without it is not ranked. Weight 3 = most important.</p>
          <ReqTable key={round} rows={rows} flags={result.flags} onChange={setRows} />
          <div className="mt-6">
            <ActionButton recruiterOnly label="Confirm and open the job" variant="primary"
              disabled={!title.trim()}
              run={async () => {
                const job = await api.confirmJob({ ...result.draft, title: title.trim(), requirements: rows.filter((r) => r.text.trim()) });
                router.push(`/jobs/${job.id}`);
              }} />
          </div>
        </Panel>
      )}
    </>
  );
}
