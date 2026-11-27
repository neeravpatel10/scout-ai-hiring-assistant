"use client";
import { useEffect, useRef, useState } from "react";
import { RotateCcw, Save } from "lucide-react";
import { toast } from "sonner";
import { ActionButton } from "@/components/action";
import { Badge, Panel } from "@/components/common";
import { api } from "@/lib/api";
import type { Preview, Template } from "@/lib/types";
import { message } from "@/lib/use-api";

const FIELD = "w-full rounded-lg border border-input bg-card px-3 py-2";

/** One template: edit, insert placeholders, see it filled in for a sample candidate, save or reset. */
export function Editor({ t, onSaved }: { t: Template; onSaved: () => void }) {
  const [subject, setSubject] = useState(t.subject);
  const [body, setBody] = useState(t.body);
  const [preview, setPreview] = useState<Preview>();
  const [problem, setProblem] = useState<string>();
  const area = useRef<HTMLTextAreaElement>(null);

  useEffect(() => { // the preview is checked like a save (an unknown placeholder is refused): 400 ms after typing stops
    const timer = setTimeout(() => {
      api.previewTemplate(t.kind, subject, body).then(
        (p) => { setPreview(p); setProblem(undefined); },
        (e) => setProblem(message(e)));
    }, 400);
    return () => clearTimeout(timer);
  }, [t.kind, subject, body]);

  function insert(name: string) {
    const el = area.current;
    const at = el?.selectionStart ?? body.length;
    setBody(body.slice(0, at) + name + body.slice(el?.selectionEnd ?? at));
    requestAnimationFrame(() => { el?.focus(); el?.setSelectionRange(at + name.length, at + name.length); });
  }
  const changed = subject !== t.subject || body !== t.body;

  return (
    <div className="grid gap-6 xl:grid-cols-2">
      <Panel title="Edit" action={t.is_default ? <Badge>default text</Badge> : <Badge tone="accent">edited</Badge>}>
        <label className="mb-1 block text-sm font-medium" htmlFor="subject">Subject</label>
        <input id="subject" className={`${FIELD} mb-4`} value={subject} onChange={(e) => setSubject(e.target.value)} />
        <div className="mb-1 text-sm font-medium">Placeholders (click to insert)</div>
        <div className="mb-3 flex flex-wrap gap-2" aria-label="Placeholders">
          {t.placeholders.map((p) => (
            <button key={p.name} type="button" title={p.means} onClick={() => insert(p.name)}
              className="rounded-full border border-primary/30 bg-primary-soft px-2.5 py-0.5 font-mono text-sm text-primary hover:bg-primary/15">{p.name}</button>
          ))}
        </div>
        <label className="mb-1 block text-sm font-medium" htmlFor="body">Body</label>
        <textarea id="body" ref={area} rows={14} className={`${FIELD} font-mono text-base`} value={body} onChange={(e) => setBody(e.target.value)} />
        {t.must_keep.length > 0 && (
          <p className="mt-2 text-sm text-muted-foreground">This template must keep: {t.must_keep.map((m) => <q key={m} className="mx-1 font-medium text-foreground">{m}</q>)}</p>
        )}
        {problem && <p role="alert" className="mt-3 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-destructive">{problem}</p>}
        {t.pending_drafts > 0 && changed && (
          <p className="mt-3 text-amber-800 dark:text-amber-300">{t.pending_drafts} pending {t.kind} draft(s) were made from the old text: after saving, draft them again.</p>
        )}
        <div className="mt-4 flex flex-wrap gap-3">
          <ActionButton label="Save template" variant="primary" icon={<Save size={18} aria-hidden />} disabled={!changed || !!problem}
            run={async () => { await api.saveTemplate(t.kind, subject, body); toast.success(`The ${t.kind} template is saved.`); }} onDone={onSaved} />
          <ActionButton label="Reset to default" icon={<RotateCcw size={18} aria-hidden />} disabled={t.is_default}
            run={async () => { await api.resetTemplate(t.kind); toast.success(`The ${t.kind} template is back to the default text.`); }} onDone={onSaved} />
        </div>
      </Panel>
      <Panel title="Preview (a sample candidate)">
        {preview ? (
          <div data-testid="preview">
            <div className="mb-3 font-semibold">Subject: {preview.subject}</div>
            <pre className="whitespace-pre-wrap rounded-lg bg-muted/60 p-4 font-sans text-base">{preview.body}</pre>
          </div>
        ) : <p className="text-muted-foreground">{problem ? "Fix the template to see the preview." : "Rendering…"}</p>}
      </Panel>
    </div>
  );
}
