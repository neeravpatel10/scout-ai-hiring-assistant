"use client";
import Link from "next/link";
import { useDraggable } from "@dnd-kit/core";
import { AlertTriangle, GripVertical } from "@/components/icons";
import { LiveBadge } from "@/components/common";
import { breakdownText } from "@/components/match";
import type { Card } from "@/lib/types";

/** What a card shows: name, LIVE, id, Match % with its bar and breakdown, flags. */
export function CardBody({ c, draggable, overlay = false }: { c: Card; draggable: boolean; overlay?: boolean }) {
  return (
    <div className={`rounded-xl border border-border bg-card p-3 ${overlay ? "rotate-1 shadow-[0_12px_32px_rgb(31_36_33/0.18)] ring-2 ring-primary" : "shadow-[0_1px_2px_rgb(31_36_33/0.05)]"}`}>
      <div className="flex items-start gap-1.5">
        {draggable && <GripVertical size={16} className="mt-1 text-muted-foreground" />}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <Link href={`/applications/${c.app_id}`} className="font-semibold leading-snug hover:text-primary hover:underline"
              onPointerDown={(e) => e.stopPropagation()}>{c.name}</Link>
            {c.live && <LiveBadge />}
          </div>
          <div className="font-mono text-sm text-muted-foreground">{c.app_id}</div>
          {c.score !== null && (
            <>
              <div className="mt-2 flex items-center gap-2">
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-subtle"><div className="h-full rounded-full bg-primary" style={{ width: `${c.score}%` }} /></div>
                <b className="text-sm tabular-nums">{c.score}%</b>
              </div>
              <div className="text-sm text-muted-foreground">{breakdownText(c)}</div>
            </>
          )}
          {c.flags.length > 0 && (
            <div className="mt-1.5 inline-flex items-center gap-1 rounded-full bg-warning-soft px-2 py-0.5 text-sm font-semibold text-warning-ink" title={c.flags.join("; ")}>
              <AlertTriangle size={16} /> {c.flags.length} flag{c.flags.length > 1 ? "s" : ""}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/** One candidate on the board: drag by the whole card (mouse, touch, or keyboard: Space, arrows, Space). */
export function BoardCard({ c, disabled }: { c: Card; disabled: boolean }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: c.app_id, data: { from: c.stage }, disabled });
  return (
    <li ref={setNodeRef} {...listeners} {...attributes} data-testid={`card-${c.app_id}`}
      aria-label={`${c.name} (${c.app_id}), Match ${c.score ?? "–"}%, stage ${c.stage}${disabled ? "" : ": drag to move"}`}
      className={`${disabled ? "" : "cursor-grab active:cursor-grabbing"} ${isDragging ? "opacity-40" : ""}`}>
      <CardBody c={c} draggable={!disabled} />
    </li>
  );
}
