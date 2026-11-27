"use client";
import { useState, type FormEvent } from "react";
import { Cpu, Loader2, Send } from "lucide-react";
import { buttonClass } from "@/components/action";
import { Badge, ErrorBox, Empty, PageTitle, Panel } from "@/components/ui";
import { api } from "@/lib/api";
import { message, useApi } from "@/lib/use-api";

type Turn = { role: "you" | "scout"; text: string; local?: boolean };

/** Ask about one job's candidates. Answers come only from the saved evaluations (1 model call per question). */
export default function Compare() {
  const jobs = useApi("jobs", api.jobs);
  const [picked, setPicked] = useState("");
  const jobId = picked || jobs.data?.find((j) => j.status === "open")?.id || "";
  const [chats, setChats] = useState<Record<string, { session?: string; turns: Turn[] }>>({});
  const chat = chats[jobId] ?? { turns: [] };
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function ask(e: FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q || !jobId) return;
    setBusy(true);
    setError(undefined);
    try {
      const r = await api.compare(jobId, q, chat.session);
      setChats((c) => ({ ...c, [jobId]: { session: r.session_id, turns: [...chat.turns, { role: "you", text: q }, { role: "scout", text: r.answer, local: r.local }] } }));
      setQuestion("");
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageTitle title="Compare" sub="Ask who to interview first, or compare two candidates. Answers use only the saved evaluations." />
      <Panel>
        <label className="mb-4 flex flex-wrap items-center gap-3 font-medium">Job
          <select className="rounded-lg border border-slate-300 bg-white px-3 py-2" value={jobId} onChange={(e) => setPicked(e.target.value)}>
            {jobs.data?.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
          </select>
        </label>
        {jobs.error && <ErrorBox error={jobs.error} onRetry={jobs.reload} />}
        <div className="mb-4 space-y-3" aria-live="polite">
          {chat.turns.map((t, i) => (
            <div key={i} className={`max-w-3xl rounded-xl px-4 py-3 ${t.role === "you" ? "ml-auto bg-accent text-white" : "bg-slate-100"}`}>
              <p className="whitespace-pre-wrap">{t.text}</p>
              {t.local && <div className="mt-2"><Badge tone="green"><Cpu size={14} aria-hidden /> answered on the local model</Badge></div>}
            </div>
          ))}
          {!chat.turns.length && <Empty>No questions yet for this job.</Empty>}
        </div>
        {error && <ErrorBox error={error} />}
        <form onSubmit={ask} className="flex gap-3">
          <label htmlFor="q" className="sr-only">Your question</label>
          <input id="q" className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2" value={question}
            onChange={(e) => setQuestion(e.target.value)} placeholder="Who should we interview first, and why?" />
          <button type="submit" className={buttonClass("primary")} disabled={busy || !question.trim() || !jobId}>
            {busy ? <Loader2 size={18} className="animate-spin" aria-hidden /> : <Send size={18} aria-hidden />} Ask
          </button>
        </form>
      </Panel>
    </>
  );
}
