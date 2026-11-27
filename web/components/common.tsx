import type { ReactNode } from "react";
import { AlertTriangle, Loader2, Radio } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardAction } from "@/components/ui/card";

export function PageTitle({ title, sub, children }: { title: string; sub?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        {sub && <p className="mt-1 text-muted-foreground">{sub}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-3">{children}</div>}
    </div>
  );
}

/** A shadcn Card with an optional title and action, at the projector's text size. */
export function Panel({ title, action, children, className = "" }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <Card className={`gap-4 py-5 text-base shadow-sm ${className}`}>
      {(title || action) && (
        <CardHeader className="px-5">
          {title && <CardTitle className="text-xl font-semibold"><h2>{title}</h2></CardTitle>}
          {action && <CardAction className="self-center">{action}</CardAction>}
        </CardHeader>
      )}
      <CardContent className="px-5">{children}</CardContent>
    </Card>
  );
}

const TONES = {
  accent: "bg-primary-soft text-primary ring-primary/20",
  gray: "bg-muted text-foreground/85 ring-border",
  green: "bg-emerald-50 text-emerald-800 ring-emerald-600/20 dark:bg-emerald-950 dark:text-emerald-300",
  amber: "bg-amber-50 text-amber-800 ring-amber-600/25 dark:bg-amber-950 dark:text-amber-300",
  red: "bg-red-50 text-red-700 ring-red-600/20 dark:bg-red-950 dark:text-red-300",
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

export function Stat({ label, value, hint, icon }: { label: string; value: ReactNode; hint?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="rounded-xl bg-card px-5 py-4 shadow-sm ring-1 ring-foreground/10">
      <div className="flex items-center justify-between gap-2 text-sm font-medium text-muted-foreground">{label}{icon && <span className="text-primary" aria-hidden>{icon}</span>}</div>
      <div className="mt-1 text-3xl font-semibold tabular-nums">{value ?? "–"}</div>
      {hint && <div className="mt-1 text-sm text-muted-foreground">{hint}</div>}
    </div>
  );
}

/** A labelled 0..max bar. `tone` picks the fill: risk is red, reward green, scores the accent. */
export function Bar({ value, max, label, tone = "accent" }: { value: number | null | undefined; max: number; label: string; tone?: "accent" | "red" | "green" }) {
  if (value === null || value === undefined) return <span className="text-muted-foreground">–</span>;
  const fill = { accent: "bg-primary", red: "bg-red-500", green: "bg-emerald-500" }[tone];
  return (
    <div className="flex min-w-28 items-center gap-2" role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-muted">
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} />
      </div>
      <span className="w-12 text-right text-sm tabular-nums">{max === 100 ? `${value}%` : `${value}/${max}`}</span>
    </div>
  );
}

export function Loading({ what = "Loading" }: { what?: string }) {
  return (
    <p className="flex items-center gap-2 py-6 text-muted-foreground" role="status">
      <Loader2 className="animate-spin" size={20} aria-hidden /> {what}…
    </p>
  );
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="my-3 flex flex-wrap items-center gap-3 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-destructive">
      <AlertTriangle size={20} aria-hidden />
      <span className="flex-1">{error}</span>
      {onRetry && <button onClick={onRetry} className="rounded-md border border-destructive/40 bg-card px-3 py-1 text-sm font-medium hover:bg-destructive/10">Try again</button>}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="py-4 text-muted-foreground">{children}</p>;
}
