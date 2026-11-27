import type { ReactNode } from "react";
import { AlertTriangle, Loader2, Radio } from "lucide-react";

export function PageTitle({ title, sub, children }: { title: string; sub?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        {sub && <p className="mt-1 text-muted">{sub}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-3">{children}</div>}
    </div>
  );
}

export function Panel({ title, action, children, className = "" }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-line bg-white p-5 shadow-sm ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          {title && <h2 className="text-xl font-semibold">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

const TONES = {
  accent: "bg-accent-soft text-accent ring-accent/20",
  gray: "bg-slate-100 text-slate-700 ring-slate-300",
  green: "bg-emerald-50 text-emerald-800 ring-emerald-600/20",
  amber: "bg-amber-50 text-amber-800 ring-amber-600/25",
  red: "bg-red-50 text-red-700 ring-red-600/20",
};
export type Tone = keyof typeof TONES;

export function Badge({ tone = "gray", children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <span title={title} className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-sm font-medium ring-1 ring-inset ${TONES[tone]}`}>
      {children}
    </span>
  );
}

/** A real person's application (Gmail or upload): scored only on the local model. */
export function LiveBadge() {
  return (
    <Badge tone="red" title="A real applicant (Gmail or upload): scored only on the local model">
      <Radio size={14} aria-hidden /> LIVE
    </Badge>
  );
}

export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-white px-5 py-4 shadow-sm">
      <div className="text-sm font-medium text-muted">{label}</div>
      <div className="mt-1 text-3xl font-semibold tabular-nums">{value ?? "–"}</div>
      {hint && <div className="mt-1 text-sm text-muted">{hint}</div>}
    </div>
  );
}

/** A labelled 0..max bar. `tone` picks the fill: risk is red, reward green, scores the accent. */
export function Bar({ value, max, label, tone = "accent" }: { value: number | null | undefined; max: number; label: string; tone?: "accent" | "red" | "green" }) {
  if (value === null || value === undefined) return <span className="text-muted">–</span>;
  const fill = { accent: "bg-accent", red: "bg-red-500", green: "bg-emerald-500" }[tone];
  return (
    <div className="flex min-w-28 items-center gap-2" role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-200">
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} />
      </div>
      <span className="w-12 text-right text-sm tabular-nums">{max === 100 ? `${value}%` : `${value}/${max}`}</span>
    </div>
  );
}

export function Loading({ what = "Loading" }: { what?: string }) {
  return (
    <p className="flex items-center gap-2 py-6 text-muted" role="status">
      <Loader2 className="animate-spin" size={20} aria-hidden /> {what}…
    </p>
  );
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="my-3 flex flex-wrap items-center gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-red-800">
      <AlertTriangle size={20} aria-hidden />
      <span className="flex-1">{error}</span>
      {onRetry && <button onClick={onRetry} className="rounded-md border border-red-300 bg-white px-3 py-1 text-sm font-medium hover:bg-red-100">Try again</button>}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="py-4 text-muted">{children}</p>;
}
