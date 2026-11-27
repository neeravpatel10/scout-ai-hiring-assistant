import type { ReactNode } from "react";
import { AlertTriangle, Inbox, Radio, type Icon } from "@/components/icons";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function PageTitle({ title, sub, children }: { title: string; sub?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-3xl">
        <h1 className="text-[2rem] font-bold">{title}</h1>
        {sub && <p className="mt-1.5 text-muted-foreground">{sub}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-3">{children}</div>}
    </div>
  );
}

/** The one card surface: white (dark: #181E1B), a 1px warm border, a very soft shadow, a 14-20px radius. */
export function Panel({ title, action, children, className = "" }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <Card className={`gap-4 rounded-2xl border border-border py-5 text-base shadow-[0_1px_2px_rgb(31_36_33/0.04),0_4px_16px_rgb(31_36_33/0.04)] ring-0 ${className}`}>
      {(title || action) && (
        <CardHeader className="px-6">
          {title && <CardTitle className="text-lg font-semibold"><h2>{title}</h2></CardTitle>}
          {action && <CardAction className="self-center">{action}</CardAction>}
        </CardHeader>
      )}
      <CardContent className="px-6">{children}</CardContent>
    </Card>
  );
}

const TONES = {
  accent: "bg-primary-soft text-primary ring-primary/25",
  gray: "bg-subtle text-foreground ring-border",
  green: "bg-success-soft text-success-ink ring-success/30",
  amber: "bg-warning-soft text-warning-ink ring-warning/35",
  red: "bg-danger-soft text-danger-ink ring-destructive/25",
  live: "bg-live-soft text-live ring-live/35",
};
export type Tone = keyof typeof TONES;

export function Badge({ tone = "gray", children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <span title={title} className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-sm font-semibold ring-1 ring-inset ${TONES[tone]}`}>
      {children}
    </span>
  );
}

/** A real person's application (Gmail or upload): scored only on the local model. Coral is used for this only. */
export function LiveBadge() {
  return (
    <Badge tone="live" title="A real applicant (Gmail or upload): scored only on the local model">
      <Radio size={16} /> LIVE
    </Badge>
  );
}

/** A KPI: an icon in a soft tinted circle, a big number, a label and a context line. */
export function Stat({ label, value, hint, icon, tone = "accent" }: { label: string; value: ReactNode; hint?: ReactNode; icon?: ReactNode; tone?: "accent" | "amber" | "green" | "gray" }) {
  const circle = { accent: "bg-primary-soft text-primary", amber: "bg-warning-soft text-warning-ink", green: "bg-success-soft text-success-ink", gray: "bg-subtle text-muted-foreground" }[tone];
  return (
    <div className="flex items-start gap-4 rounded-2xl border border-border bg-card px-5 py-4 shadow-[0_1px_2px_rgb(31_36_33/0.04)]">
      {icon && <span className={`grid size-11 shrink-0 place-items-center rounded-full ${circle}`} aria-hidden>{icon}</span>}
      <div className="min-w-0">
        <div className="text-3xl font-bold tabular-nums leading-tight">{value ?? "–"}</div>
        <div className="text-sm font-semibold">{label}</div>
        {hint && <div className="mt-0.5 text-sm text-muted-foreground">{hint}</div>}
      </div>
    </div>
  );
}

/** A labelled 0..max bar. Scores are teal; risk uses danger, reward sage. The number is always printed beside it. */
export function Bar({ value, max, label, tone = "accent" }: { value: number | null | undefined; max: number; label: string; tone?: "accent" | "red" | "green" }) {
  if (value === null || value === undefined) return <span className="text-muted-foreground">–</span>;
  const fill = { accent: "bg-primary", red: "bg-destructive", green: "bg-success" }[tone];
  return (
    <div className="flex min-w-28 items-center gap-2" role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-subtle ring-1 ring-inset ring-border">
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} />
      </div>
      <span className="w-12 text-right text-sm font-semibold tabular-nums">{max === 100 ? `${value}%` : `${value}/${max}`}</span>
    </div>
  );
}

/** A loading placeholder shaped like content (skeleton rows), announced to screen readers as "Loading …". */
export function Loading({ what = "Loading", rows = 3 }: { what?: string; rows?: number }) {
  return (
    <div role="status" className="space-y-3 py-2" aria-live="polite">
      <span className="sr-only">{what}…</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-3" aria-hidden>
          <div className="size-9 shrink-0 animate-pulse rounded-full bg-subtle" />
          <div className="flex-1 space-y-2">
            <div className="h-3.5 animate-pulse rounded-full bg-subtle" style={{ width: `${70 - i * 12}%` }} />
            <div className="h-3 w-1/3 animate-pulse rounded-full bg-subtle" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="my-3 flex flex-wrap items-center gap-3 rounded-xl border border-destructive/30 bg-danger-soft px-4 py-3 text-danger-ink">
      <AlertTriangle size={20} />
      <span className="flex-1 font-medium">{error}</span>
      {onRetry && <button onClick={onRetry} className="rounded-lg border border-destructive/40 bg-card px-3 py-1 text-sm font-semibold hover:bg-danger-soft">Try again</button>}
    </div>
  );
}

/** An empty state: a soft icon, one sentence, an optional next step. */
export function Empty({ children, icon: I = Inbox, action }: { children: ReactNode; icon?: Icon; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-border px-6 py-8 text-center text-muted-foreground">
      <span className="grid size-11 place-items-center rounded-full bg-subtle" aria-hidden><I size={24} /></span>
      <p className="max-w-md">{children}</p>
      {action}
    </div>
  );
}
