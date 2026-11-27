"use client";
import { useState, type FormEvent } from "react";
import { Code2, Cpu, Loader2, Send, Sparkles } from "@/components/icons";
import { buttonClass } from "@/components/action";
import { modelLabel } from "@/components/header";
import { Badge, ErrorBox, Empty } from "@/components/common";
import { api } from "@/lib/api";
import type { CompareAnswer, Settings } from "@/lib/types";
import { message, useApi } from "@/lib/use-api";

const CHIPS = ["Who should we interview first?", "Compare the top two on must-haves", "Who is the weakest and why?"];
type Turn = { question: string; reply: CompareAnswer };

/** "⟨unverified: …⟩" marks a quote code could not find in the checked quotes or the resume: shown in amber. */
function Answer({ text }: { text: string }) {
  const parts = text.split(/⟨unverified:\s*(.*?)⟩/g); // odd indexes are the unverified spans
  return (
    <p className="whitespace-pre-wrap">
      {parts.map((p, i) => i % 2 ? (
        <mark key={i} className="rounded bg-warning-soft px-1 text-warning-ink ring-1 ring-warning/50"
          title="Not found in the checked quotes or the resume: the AI's words, not the candidate's">{p}</mark>
      ) : p)}
    </p>
  );
}

function AnsweredBy({ r, s }: { r: CompareAnswer; s?: Settings }) {
  if (r.answered_by === "code") return <Badge tone="gray"><Code2 size={14} aria-hidden /> answered by code (0 model calls)</Badge>;
  const name = s ? modelLabel(r.local ? s.live_model : s.model) : r.local ? "local Llama" : "Gemini";
  return <Badge tone={r.local ? "green" : "accent"}>{r.local ? <Cpu size={14} aria-hidden /> : <Sparkles size={14} aria-hidden />} answered by {name}</Badge>;
}

/** The chat over the comparison table: one session per job + candidate set (the parent remounts it on a change). */
export function Chat({ jobId, appIds }: { jobId: string; appIds: string[] }) {
  const settings = useApi("settings", api.settings).data;
  const [turns, setTurns] = useState<Turn[]>([]);
  const [session, setSession] = useState<string>();
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function ask(q: string) {
    if (!q.trim()) return;
    setBusy(true);
    setError(undefined);
    try {
      const reply = await api.compare(jobId, q.trim(), session, appIds);
      setSession(reply.session_id);
      setTurns((t) => [...t, { question: q.trim(), reply }]);
      setQuestion("");
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); ask(question); };

  return (
    <div>
      <div className="mb-4 space-y-4" aria-live="polite" aria-label="Answers">
        {turns.map((t, i) => (
          <div key={i} className="space-y-2">
            <div className="ml-auto max-w-3xl rounded-xl bg-primary px-4 py-3 text-primary-foreground">{t.question}</div>
            <div className="max-w-3xl rounded-xl bg-muted px-4 py-3" data-testid="answer">
              <Answer text={t.reply.answer} />
              <div className="mt-2 flex flex-wrap gap-2">
                <AnsweredBy r={t.reply} s={settings} />
                {t.reply.unverified.length > 0 && <Badge tone="amber">{t.reply.unverified.length} unverified quote(s)</Badge>}
              </div>
            </div>
          </div>
        ))}
        {!turns.length && <Empty>Ask a question, or pick one below. Answers use only the table above.</Empty>}
      </div>
      {error && <ErrorBox error={error} />}
      <div className="mb-3 flex flex-wrap gap-2" aria-label="Suggested questions">
        {CHIPS.map((c) => (
          <button key={c} type="button" disabled={busy} onClick={() => ask(c)}
            className="rounded-full border border-primary/30 bg-primary-soft px-3 py-1 text-primary hover:bg-primary/15 disabled:opacity-50">{c}</button>
        ))}
      </div>
      <form onSubmit={submit} className="flex gap-3">
        <label htmlFor="q" className="sr-only">Your question</label>
        <input id="q" className="flex-1 rounded-lg border border-input bg-card px-3 py-2" value={question}
          onChange={(e) => setQuestion(e.target.value)} placeholder="Who should we interview first, and why?" />
        <button type="submit" className={buttonClass("primary")} disabled={busy || !question.trim()}>
          {busy ? <Loader2 size={18} className="animate-spin" aria-hidden /> : <Send size={18} aria-hidden />} Ask
        </button>
      </form>
    </div>
  );
}
