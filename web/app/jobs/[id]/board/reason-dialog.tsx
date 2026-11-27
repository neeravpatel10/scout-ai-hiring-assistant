"use client";
import { useState } from "react";
import { buttonClass } from "@/components/action";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { REJECT_REASONS } from "@/lib/use-api";

export type PendingMove = { appId: string; name: string; to: string };

/** Rejected and withdrawn need a reason (the API refuses without one): asked for after the drop, before the move. */
export function ReasonDialog({ move, onCancel, onConfirm }: { move: PendingMove | null; onCancel: () => void; onConfirm: (reason: string) => void }) {
  const [why, setWhy] = useState("");
  const [other, setOther] = useState("");
  const reason = why === "other" ? `other: ${other.trim()}` : why;
  const ready = why && (why !== "other" || other.trim());
  const field = "w-full rounded-lg border border-input bg-card px-3 py-2";

  return (
    <Dialog open={move !== null} onOpenChange={(open) => { if (!open) { setWhy(""); setOther(""); onCancel(); } }}>
      <DialogContent className="text-base sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="text-xl">Move {move?.name} to {move?.to}</DialogTitle>
          <DialogDescription>A reason is required. It is saved in the history and the audit log.</DialogDescription>
        </DialogHeader>
        <label className="block text-sm font-medium">Reason
          <select className={field} value={why} onChange={(e) => setWhy(e.target.value)}>
            <option value="">Choose a reason…</option>
            {REJECT_REASONS.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </label>
        {why === "other" && (
          <label className="block text-sm font-medium">Say why
            <input className={field} value={other} onChange={(e) => setOther(e.target.value)} placeholder="e.g. took another offer" />
          </label>
        )}
        <DialogFooter>
          <button type="button" className={buttonClass("secondary")} onClick={() => { setWhy(""); setOther(""); onCancel(); }}>Cancel</button>
          <button type="button" className={buttonClass("primary")} disabled={!ready}
            onClick={() => { onConfirm(reason); setWhy(""); setOther(""); }}>Move</button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
