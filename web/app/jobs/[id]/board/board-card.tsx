"use client";
import Link from "next/link";
import { useDraggable } from "@dnd-kit/core";
import { AlertTriangle, GripVertical } from "lucide-react";
import { LiveBadge } from "@/components/common";
import { breakdownText } from "@/components/match";
import type { Card } from "@/lib/types";

/** One candidate on the board: drag by the whole card (mouse, touch, or keyboard: Space, arrows, Space). */
export function BoardCard({ c, disabled }: { c: Card; disabled: boolean }) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id: c.app_id, data: { from: c.stage }, disabled });
  const style = transform ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` } : undefined;
  return (
    <li ref={setNodeRef} style={style} {...listeners} {...attributes} data-testid={`card-${c.app_id}`}
      aria-label={`${c.name} (${c.app_id}), Match ${c.score ?? "–"}%, stage ${c.stage}${disabled ? "" : ": drag to move"}`}
      className={`rounded-lg border border-border bg-card p-3 shadow-sm ${disabled ? "" : "cursor-grab active:cursor-grabbing"} ${isDragging ? "z-50 opacity-80 shadow-lg ring-2 ring-primary" : ""}`}>
      <div className="flex items-start gap-2">
        {!disabled && <GripVertical size={16} className="mt-1 shrink-0 text-muted-foreground" aria-hidden />}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <Link href={`/applications/${c.app_id}`} className="font-semibold text-primary hover:underline"
              onPointerDown={(e) => e.stopPropagation()}>{c.name}</Link>
            {c.live && <LiveBadge />}
          </div>
          <div className="font-mono text-sm text-muted-foreground">{c.app_id}</div>
          <div className="mt-1 text-sm">
            <b className="tabular-nums">{c.score === null ? "–" : `${c.score}%`}</b> Match
            {c.score !== null && <span className="text-muted-foreground"> · {breakdownText(c)}</span>}
          </div>
          {c.flags.length > 0 && (
            <div className="mt-1 flex items-center gap-1 text-sm text-amber-700 dark:text-amber-300" title={c.flags.join("; ")}>
              <AlertTriangle size={14} aria-hidden /> {c.flags.length} flag{c.flags.length > 1 ? "s" : ""}
            </div>
          )}
        </div>
      </div>
    </li>
  );
}
