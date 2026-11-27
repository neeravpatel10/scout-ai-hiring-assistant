"use client";
import { useState, type ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { RECRUITER_ONLY, useIsRecruiter } from "@/lib/auth";
import { message } from "@/lib/use-api";
import { ErrorBox, Loading } from "./ui";

type Query<R> = { data?: R; error?: string; loading: boolean; reload: () => void };

/** Loading, error (with retry) or the data. A failed refresh keeps the last data and shows the error above it. */
export function Async<R>({ q, what, children }: { q: Query<R>; what?: string; children: (data: R) => ReactNode }) {
  if (q.data === undefined) return q.error ? <ErrorBox error={q.error} onRetry={q.reload} /> : <Loading what={what} />;
  return (
    <>
      {q.error && <ErrorBox error={q.error} onRetry={q.reload} />}
      {children(q.data)}
    </>
  );
}

const STYLES = {
  primary: "bg-accent text-white hover:bg-indigo-700 border-accent",
  secondary: "bg-white text-ink hover:bg-slate-50 border-slate-300",
  danger: "bg-red-600 text-white hover:bg-red-700 border-red-600",
};
export type Variant = keyof typeof STYLES;

export function buttonClass(variant: Variant = "secondary") {
  return `inline-flex items-center justify-center gap-2 rounded-lg border px-4 py-2 font-medium shadow-sm transition disabled:cursor-not-allowed disabled:opacity-50 ${STYLES[variant]}`;
}

/** A button that runs an API call: a spinner while it runs, the API's error text if it fails, an optional result line. */
export function ActionButton({ label, busyLabel, run, variant = "secondary", disabled, icon, onDone, recruiterOnly }: {
  label: string;
  recruiterOnly?: boolean; // a hiring manager sees it disabled, with a "Recruiter only" tooltip
  busyLabel?: string; // shown while it runs, for slow calls (a Gmail sign-in waits up to 3 minutes)
  run: () => Promise<string | void>;
  variant?: Variant;
  disabled?: boolean;
  icon?: ReactNode;
  onDone?: (result?: string) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const isRecruiter = useIsRecruiter();
  const locked = recruiterOnly && !isRecruiter;

  async function click() {
    setBusy(true);
    setResult(null);
    try {
      const text = await run();
      setResult(text ? { ok: true, text } : null);
      onDone?.(text || undefined);
    } catch (error) {
      setResult({ ok: false, text: message(error) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <span className="inline-flex flex-col gap-1" title={locked ? RECRUITER_ONLY : undefined}>
      <button type="button" className={buttonClass(variant)} onClick={click} disabled={disabled || busy || locked}>
        {busy ? <Loader2 size={18} className="animate-spin" aria-hidden /> : icon}
        {busy && busyLabel ? busyLabel : label}
      </button>
      {result && (
        <span role={result.ok ? "status" : "alert"} className={`max-w-md text-sm ${result.ok ? "text-emerald-700" : "text-red-700"}`}>
          {result.text}
        </span>
      )}
    </span>
  );
}

/** A page-level result line that outlives the button that caused it (an approved draft leaves the list). */
export function Flash({ text }: { text?: string }) {
  if (!text) return null;
  return <p role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-emerald-900">{text}</p>;
}
