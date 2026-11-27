"use client";
import { useState, type ReactNode } from "react";
import { Loader2 } from "@/components/icons";
import { cn } from "cn";
import { buttonVariants } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { RECRUITER_ONLY, useIsRecruiter } from "@/lib/auth";
import { message } from "@/lib/use-api";
import { ErrorBox, Loading } from "./common";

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

const VARIANT = { primary: "default", secondary: "outline", danger: "destructive" } as const;
export type Variant = keyof typeof VARIANT;

/** shadcn/ui's button, one size up for the projector (18px base). */
export function buttonClass(variant: Variant = "secondary") {
  return cn(buttonVariants({ variant: VARIANT[variant], size: "lg" }), "h-10 gap-2 rounded-xl px-4 text-base font-semibold",
    variant === "primary" && "hover:bg-primary-hover", variant === "secondary" && "border-input bg-card hover:bg-subtle",
    variant === "danger" && "bg-danger-soft text-danger-ink hover:bg-destructive hover:text-card");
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

  const button = (
    <button type="button" className={buttonClass(variant)} onClick={click} disabled={disabled || busy || locked}>
      {busy ? <Loader2 size={18} className="animate-spin" aria-hidden /> : icon}
      {busy && busyLabel ? busyLabel : label}
    </button>
  );
  return (
    <span className="inline-flex flex-col gap-1">
      {locked ? (
        <Tooltip>
          {/* a disabled button gets no pointer events: the tooltip hangs on its wrapper */}
          <TooltipTrigger asChild><span tabIndex={0} title={RECRUITER_ONLY}>{button}</span></TooltipTrigger>
          <TooltipContent>{RECRUITER_ONLY}</TooltipContent>
        </Tooltip>
      ) : button}
      {result && (
        <span role={result.ok ? "status" : "alert"} className={`max-w-md text-sm ${result.ok ? "text-success-ink" : "text-danger-ink"}`}>
          {result.text}
        </span>
      )}
    </span>
  );
}

/** A page-level result line that outlives the button that caused it (an approved draft leaves the list). */
export function Flash({ text }: { text?: string }) {
  if (!text) return null;
  return <p role="status" className="mb-4 rounded-xl border border-success/30 bg-success-soft px-4 py-3 font-medium text-success-ink">{text}</p>;
}
