"use client";
import { useState } from "react";
import { DndContext, DragOverlay, KeyboardSensor, PointerSensor, useDroppable, useSensor, useSensors, type DragEndEvent } from "@dnd-kit/core";
import { toast } from "sonner";
import { Async } from "@/components/action";
import { PageTitle } from "@/components/common";
import { JobTabs } from "@/components/job-tabs";
import { STAGE_COLOR } from "@/components/funnel";
import { api } from "@/lib/api";
import { MANAGER_STAGES, RECRUITER_ONLY, useIsRecruiter } from "@/lib/auth";
import type { Card } from "@/lib/types";
import { message, useApi } from "@/lib/use-api";
import { BoardCard, CardBody } from "./board-card";
import { ReasonDialog, type PendingMove } from "./reason-dialog";

const OPEN = ["new", "screened", "shortlisted", "interview", "offer", "hired"];
const CLOSED = ["rejected", "withdrawn", "needs_human"];

function Column({ stage, cards, allowed, dragging }: { stage: string; cards: Card[]; allowed: boolean; dragging: boolean }) {
  const { setNodeRef, isOver } = useDroppable({ id: stage, disabled: !allowed });
  return (
    <section ref={setNodeRef} aria-label={`${stage.replace("_", " ")} column`} data-testid={`column-${stage}`}
      title={allowed ? undefined : RECRUITER_ONLY}
      className={`flex min-w-44 flex-1 flex-col overflow-hidden rounded-2xl border border-border bg-subtle/70 transition ${isOver ? "border-primary bg-primary-soft" : ""} ${dragging && !allowed ? "opacity-50" : ""}`}>
      <div className={`h-1.5 ${STAGE_COLOR[stage]}`} aria-hidden />
      <h2 className="flex items-center gap-2 px-3 pb-2 pt-2.5 font-semibold capitalize">
        {stage.replace("_", " ")}
        <span className="ml-auto rounded-full bg-card px-2 text-sm font-bold tabular-nums text-muted-foreground ring-1 ring-border" aria-label={`${cards.length} people`}>{cards.length}</span>
      </h2>
      <ul className="flex min-h-28 flex-col gap-2 px-2 pb-2">
        {cards.map((c) => <BoardCard key={c.app_id} c={c} disabled={!allowed} />)}
      </ul>
    </section>
  );
}

/** The job's pipeline as columns. A drop calls the same POST /applications/{id}/stage as the profile's Move button. */
export function BoardView({ id }: { id: string }) {
  const job = useApi(`job:${id}`, () => api.job(id));
  const ranking = useApi(`ranking:${id}`, () => api.ranking(id));
  const recruiter = useIsRecruiter();
  const [showClosed, setShowClosed] = useState(false);
  const [pending, setPending] = useState<PendingMove | null>(null);
  const [dragging, setDragging] = useState<string | null>(null);
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }), useSensor(KeyboardSensor));
  const may = (stage: string) => recruiter || MANAGER_STAGES.includes(stage);

  async function move(appId: string, to: string, reason = "") {
    try {
      await api.moveStage(appId, to, reason);
      toast.success(`${appId} moved to ${to.replace("_", " ")}`);
    } catch (e) {
      toast.error(message(e));
    }
    ranking.reload();
  }
  function onDragEnd(e: DragEndEvent) {
    setDragging(null);
    const to = e.over?.id as string | undefined;
    const c = [...(ranking.data?.ranked ?? []), ...(ranking.data?.others ?? [])].find((x) => x.app_id === e.active.id);
    if (!to || !c || to === c.stage) return;
    if (to === "rejected" || to === "withdrawn") setPending({ appId: c.app_id, name: c.name, to });
    else move(c.app_id, to);
  }

  return (
    <>
      <PageTitle title={job.data ? `Board: ${job.data.title}` : "Board"}
        sub="Drag a card to move it. Rejected and withdrawn ask for a reason. Every move is saved in the history and the audit log.">
        <JobTabs id={id} on="board" />
      </PageTitle>
      <Async q={ranking} what="Loading the board">
        {({ ranked, others }) => {
          const all = [...ranked, ...others];
          const closedCount = all.filter((c) => CLOSED.includes(c.stage)).length;
          return (
            <>
              <label className="mb-3 inline-flex items-center gap-2">
                <input type="checkbox" className="size-4 accent-primary" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} />
                Show rejected, withdrawn and needs-a-person ({closedCount})
              </label>
              <DndContext sensors={sensors} onDragStart={(e) => setDragging(String(e.active.id))} onDragCancel={() => setDragging(null)} onDragEnd={onDragEnd}>
                {/* the 6 open stages fit at 1600px; narrower, the row scrolls under a soft right-edge fade */}
                <div className="flex gap-3 overflow-x-auto pb-3 [mask-image:linear-gradient(to_right,black_94%,transparent)] min-[1500px]:[mask-image:none]">
                  {OPEN.map((s) => <Column key={s} stage={s} cards={all.filter((c) => c.stage === s)} allowed={may(s)} dragging={dragging !== null} />)}
                </div>
                {showClosed && (
                  <section aria-label="Closed stages" className="mt-3">
                    <h2 className="mb-2 text-sm font-semibold uppercase tracking-wider text-muted-foreground">Closed</h2>
                    <div className="flex gap-3 overflow-x-auto pb-3">
                      {CLOSED.map((s) => <Column key={s} stage={s} cards={all.filter((c) => c.stage === s)} allowed={may(s)} dragging={dragging !== null} />)}
                    </div>
                  </section>
                )}
                <DragOverlay dropAnimation={{ duration: 180 }}>
                  {dragging && (() => { const c = all.find((x) => x.app_id === dragging); return c ? <CardBody c={c} draggable overlay /> : null; })()}
                </DragOverlay>
              </DndContext>
            </>
          );
        }}
      </Async>
      <ReasonDialog move={pending} onCancel={() => setPending(null)}
        onConfirm={(reason) => { if (pending) move(pending.appId, pending.to, reason); setPending(null); }} />
    </>
  );
}
