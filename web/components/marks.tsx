import { Check, HelpCircle, X } from "lucide-react";
import type { Req } from "@/lib/types";
import { Badge, type Tone } from "./ui";

/** ✓ = met with a quote found in the application, ? = unclear, ✗ = not met (or a quote code could not find). */
type Markable = Pick<Req, "text" | "verified" | "verdict">;

export function markOf(r: Markable): "met" | "unclear" | "not" {
  return r.verified ? "met" : r.verdict === "unclear" ? "unclear" : "not";
}

const MARK = {
  met: { Icon: Check, cls: "text-emerald-600", word: "met, quote checked" },
  unclear: { Icon: HelpCircle, cls: "text-amber-600", word: "unclear" },
  not: { Icon: X, cls: "text-red-600", word: "not met or quote not found" },
};

export function Mark({ r, size = 20 }: { r: Markable; size?: number }) {
  const { Icon, cls, word } = MARK[markOf(r)];
  return (
    <span title={`${r.text}: ${word}`} className={cls}>
      <Icon size={size} strokeWidth={3} aria-label={`${r.text}: ${word}`} />
    </span>
  );
}

export function MustMarks({ must }: { must: Req[] }) {
  if (!must.length) return <span className="text-muted">–</span>;
  return <span className="inline-flex gap-0.5">{must.map((r) => <Mark key={r.id} r={r} />)}</span>;
}

const STAGE_TONE: Record<string, Tone> = {
  shortlisted: "accent", interview: "accent", offer: "green", hired: "green",
  rejected: "red", withdrawn: "gray", needs_human: "amber",
};

export function StageBadge({ stage }: { stage: string }) {
  return <Badge tone={STAGE_TONE[stage] ?? "gray"}>{stage.replace("_", " ")}</Badge>;
}
