import { Check, HelpCircle, X } from "@/components/icons";
import type { Req } from "@/lib/types";
import { Badge, type Tone } from "./common";

/** ✓ = met with a quote found in the application, ? = unclear, ✗ = not met (or a quote code could not find). */
type Markable = Pick<Req, "text" | "verified" | "verdict">;

export function markOf(r: Markable): "met" | "unclear" | "not" {
  return r.verified ? "met" : r.verdict === "unclear" ? "unclear" : "not";
}

// met = sage, unclear = amber, not met = danger: the same three colours everywhere, always with a shape (✓ ? ✗) too
const MARK = {
  met: { Icon: Check, cls: "bg-success-soft text-success-ink", word: "met, quote checked" },
  unclear: { Icon: HelpCircle, cls: "bg-warning-soft text-warning-ink", word: "unclear" },
  not: { Icon: X, cls: "bg-danger-soft text-danger-ink", word: "not met or quote not found" },
};

/** A ✓ / ? / ✗ chip. */
export function Mark({ r, size = 20 }: { r: Markable; size?: number }) {
  const { Icon, cls, word } = MARK[markOf(r)];
  const box = size <= 16 ? "size-6" : "size-7";
  return (
    <span title={`${r.text}: ${word}`} className={`grid ${box} shrink-0 place-items-center rounded-full ${cls}`}>
      <Icon size={size <= 16 ? 16 : 20} aria-label={`${r.text}: ${word}`} />
    </span>
  );
}

export function MustMarks({ must }: { must: Req[] }) {
  if (!must.length) return <span className="text-muted-foreground">–</span>;
  return <span className="inline-flex gap-1">{must.map((r) => <Mark key={r.id} r={r} size={16} />)}</span>;
}

const STAGE_TONE: Record<string, Tone> = {
  screened: "accent", shortlisted: "accent", interview: "accent", offer: "green", hired: "green",
  rejected: "red", withdrawn: "gray", needs_human: "amber",
};
const DOT: Record<string, string> = {
  new: "bg-stage-1", screened: "bg-stage-2", shortlisted: "bg-stage-3", interview: "bg-stage-4", offer: "bg-stage-5",
  hired: "bg-stage-6", rejected: "bg-destructive", withdrawn: "bg-input", needs_human: "bg-warning",
};

/** A stage pill with its ramp colour as a dot, so the board, the ranking and the profile all match. */
export function StageBadge({ stage }: { stage: string }) {
  return (
    <Badge tone={STAGE_TONE[stage] ?? "gray"}>
      <span className={`size-2 rounded-full ${DOT[stage] ?? "bg-input"}`} aria-hidden /> {stage.replace("_", " ")}
    </Badge>
  );
}
