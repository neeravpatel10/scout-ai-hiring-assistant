"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { FileDown, Trash2 } from "@/components/icons";
import { ActionButton } from "@/components/action";
import { Badge, Panel } from "@/components/common";
import { api, download } from "@/lib/api";
import type { Profile } from "@/lib/types";

const FIELD = "w-full rounded-lg border border-input bg-card px-3 py-2";

export function NotesPanel({ p, onDone }: { p: Profile; onDone: () => void }) {
  const [body, setBody] = useState("");
  return (
    <Panel title="Notes">
      <ul className="mb-3 space-y-2">
        {p.notes.map((n, i) => (
          <li key={n.id ?? i}>{n.body} <span className="text-sm text-muted-foreground">({n.author}, {n.at})</span></li>
        ))}
        {!p.notes.length && <li className="text-muted-foreground">No notes yet.</li>}
      </ul>
      <label className="mb-2 block text-sm font-medium" htmlFor="note">Add a note (contact details are removed when it is saved)</label>
      <textarea id="note" className={FIELD} rows={2} value={body} onChange={(e) => setBody(e.target.value)} />
      <div className="mt-2">
        <ActionButton label="Save note" disabled={!body.trim()}
          run={async () => { await api.addNote(p.card.app_id, body); setBody(""); }} onDone={onDone} />
      </div>
    </Panel>
  );
}

export function EmailsPanel({ p, onDone }: { p: Profile; onDone: () => void }) {
  const id = p.card.app_id;
  return (
    <Panel title="Emails" action={<span className="text-sm text-muted-foreground">to {p.candidate.masked_email}</span>}>
      <ul className="mb-3 space-y-1">
        {p.emails.map((d) => (
          <li key={d.id} className="flex flex-wrap items-center gap-2">
            <b>{d.kind}</b> <span className="font-mono text-sm">{d.id}</span>
            <Badge tone={d.status === "pending" ? "amber" : d.status === "rejected" ? "gray" : "green"}>{d.status}</Badge>
            <span className="text-sm text-muted-foreground">{d.result}</span>
          </li>
        ))}
        {!p.emails.length && <li className="text-muted-foreground">No emails drafted.</li>}
      </ul>
      <div className="flex flex-wrap gap-3">
        <ActionButton recruiterOnly label="Draft an invite" run={async () => `Draft ${(await api.draftEmail(id, "invite")).id} waits in Approvals.`} onDone={onDone} />
        <ActionButton recruiterOnly label="Draft a rejection" run={async () => `Draft ${(await api.draftEmail(id, "reject")).id} waits in Approvals.`} onDone={onDone} />
      </div>
      <h3 className="mt-5 mb-2 font-semibold">LaTeX profile</h3>
      <ActionButton label={`Download profile.tex (1 model call${p.live ? ", local" : ""})`} icon={<FileDown size={18} aria-hidden />}
        run={async () => { download(`${id}_profile.tex`, await api.profileTex(id), "application/x-tex"); return "Downloaded."; }} />
    </Panel>
  );
}

/** Type-to-confirm: the person's every record and file are deleted; one audit row (ids and counts) stays. */
export function ErasePanel({ p }: { p: Profile }) {
  const [typed, setTyped] = useState("");
  const router = useRouter();
  const word = p.card.app_id;
  return (
    <Panel title="Erase this candidate" className="border-destructive/30">
      <p className="mb-3">Deletes every application, file, note and vector of <b>{p.candidate.display_name}</b>. The audit log keeps one row saying it happened. This cannot be undone.</p>
      <label className="mb-2 block text-sm font-medium" htmlFor="erase">Type <code className="rounded bg-muted px-1">{word}</code> to confirm</label>
      <input id="erase" className={`${FIELD} mb-3 max-w-xs font-mono`} value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
      <ActionButton recruiterOnly label="Erase permanently" variant="danger" icon={<Trash2 size={18} aria-hidden />} disabled={typed.trim() !== word}
        run={async () => { await api.erase(p.candidate.id); }} onDone={() => router.push(`/jobs/${p.card.job_id}`)} />
    </Panel>
  );
}
