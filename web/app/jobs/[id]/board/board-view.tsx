"use client";
import { useState } from "react";
import { DndContext, KeyboardSensor, PointerSensor, useDroppable, useSensor, useSensors, type DragEndEvent } from "@dnd-kit/core";
import { toast } from "sonner";
import { Async } from "@/components/action";
import { PageTitle } from "@/components/common";
import { JobTabs } from "@/components/job-tabs";
import { STAGE_COLOR } from "@/components/funnel";
import { api } from "@/lib/api";
import { MANAGER_STAGES, RECRUITER_ONLY, useIsRecruiter } from "@/lib/auth";
import type { Card } from "@/lib/types";
import { message, useApi } from "@/lib/use-api";
import { BoardCard } from "./board-card";
import { ReasonDialog, type PendingMove } from "./reason-dialog";

const OPEN = ["new", "screened", "shortlisted", "interview", "offer", "hired"];
const CLOSED = ["rejected", "withdrawn", "needs_human"];

function Column({ stage, cards, allowed, dragging }: { stage: string; cards: Card[]; allowed: boolean; dragging: boolean }) {
  const { setNodeRef, isOver } = useDroppable({ id: stage, disabled: !allowed });
  return (
    <section ref={setNodeRef} aria-label={`${stage.replace("_", " ")} column`} data-testid={`column-${stage}`}
      title={allowed ? undefined : RECRUITER_ONLY}
      className={`flex min-w-48 flex-1 flex-col rounded-xl bg-muted/60 p-2 ring-1 ring-border transition ${isOver ? "bg-primary-soft ring-2 ring-primary" : ""} ${dragging && !allowed ? "opacity-50" : ""}`}>
      <h2 className="flex items-center gap-2 px-2 py-1.5 font-semibold capitalize">
        <span className={`size-2.5 rounded-full ${STAGE_COLOR[stage]}`} aria-hidden /> {stage.replace("_", " ")}
        <span className="ml-auto rounded-full bg-card px-2 text-sm tabular-nums text-muted-foreground" aria-label={`${cards.length} people`}>{cards.length}</span>
      </h2>
      <ul className="flex min-h-24 flex-col gap-2">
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
  const [dragging, setDragging] = useState(false);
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
    setDragging(false);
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
          const stages = showClosed ? [...OPEN, ...CLOSED] : OPEN;
          const closedCount = all.filter((c) => CLOSED.includes(c.stage)).length;
          return (
            <>
              <label className="mb-3 inline-flex items-center gap-2">
                <input type="checkbox" className="size-4 accent-primary" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} />
                Show rejected, withdrawn and needs-a-person ({closedCount})
              </label>
              <DndContext sensors={sensors} onDragStart={() => setDragging(true)} onDragCancel={() => setDragging(false)} onDragEnd={onDragEnd}>
                <div className="flex gap-3 overflow-x-auto pb-4">
                  {stages.map((s) => <Column key={s} stage={s} cards={all.filter((c) => c.stage === s)} allowed={may(s)} dragging={dragging} />)}
                </div>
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
