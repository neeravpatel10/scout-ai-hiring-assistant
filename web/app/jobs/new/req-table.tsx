"use client";
import { Plus, Trash2 } from "@/components/icons";
import { buttonClass } from "@/components/action";
import type { Flag, Requirement } from "@/lib/types";

const CELL = "w-full rounded-md border border-input bg-card px-2 py-1.5";
const KINDS = ["skill", "experience", "education", "language", "other"];

export function blankReq(n: number): Requirement {
  return { id: `r${n}`, text: "", must: false, weight: 2, kind: "skill", synonyms: [], min_years: null, jd_quote: "" };
}

/** The requirements as an editable table. must ticked = a gate: a candidate without it is not ranked. */
export function ReqTable({ rows, flags, onChange }: { rows: Requirement[]; flags: Flag[]; onChange: (rows: Requirement[]) => void }) {
  const set = (i: number, patch: Partial<Requirement>) => onChange(rows.map((r, k) => (k === i ? { ...r, ...patch } : r)));
  const nextId = () => Math.max(0, ...rows.map((r) => Number(r.id.replace(/\D/g, "")) || 0)) + 1;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left" aria-label="Requirements">
        <thead className="text-sm text-muted-foreground">
          <tr>
            <th className="py-2 pr-2">Requirement</th><th className="pr-2">Must</th><th className="pr-2">Weight</th>
            <th className="pr-2">Kind</th><th className="pr-2">Synonyms (comma-separated)</th><th className="pr-2">Flags</th><th><span className="sr-only">Delete</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => {
            const mine = flags.filter((f) => f.req_id === r.id);
            return (
              <tr key={r.id || i} className="border-t border-border align-top">
                <td className="min-w-72 py-2 pr-2">
                  <input aria-label={`Requirement ${i + 1}`} className={CELL} value={r.text} onChange={(e) => set(i, { text: e.target.value })} />
                  {r.jd_quote && <div className="mt-1 text-sm text-muted-foreground italic">JD: “{r.jd_quote}”</div>}
                </td>
                <td className="py-3 pr-2 text-center">
                  <input type="checkbox" aria-label={`Must-have ${i + 1}`} className="size-5 accent-primary" checked={r.must} onChange={(e) => set(i, { must: e.target.checked })} />
                </td>
                <td className="py-2 pr-2">
                  <select aria-label={`Weight ${i + 1}`} className={CELL} value={r.weight} onChange={(e) => set(i, { weight: Number(e.target.value) })}>
                    {[1, 2, 3].map((w) => <option key={w} value={w}>{w}</option>)}
                  </select>
                </td>
                <td className="py-2 pr-2">
                  <select aria-label={`Kind ${i + 1}`} className={CELL} value={r.kind} onChange={(e) => set(i, { kind: e.target.value })}>
                    {KINDS.map((k) => <option key={k}>{k}</option>)}
                  </select>
                </td>
                <td className="min-w-56 py-2 pr-2">
                  <input aria-label={`Synonyms ${i + 1}`} className={CELL} defaultValue={r.synonyms.join(", ")}
                    onBlur={(e) => set(i, { synonyms: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
                </td>
                <td className="max-w-72 py-2 pr-2 text-sm">
                  {mine.map((f) => (
                    <div key={f.message} className={f.level === "error" ? "text-danger-ink" : "text-warning-ink"}>{f.level}: {f.message}</div>
                  ))}
                </td>
                <td className="py-2">
                  <button type="button" aria-label={`Delete requirement ${i + 1}`} className="rounded-md p-2 text-muted-foreground hover:bg-danger-soft hover:text-danger-ink"
                    onClick={() => onChange(rows.filter((_, k) => k !== i))}>
                    <Trash2 size={18} aria-hidden />
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <button type="button" className={`${buttonClass()} mt-3`} onClick={() => onChange([...rows, blankReq(nextId())])}>
        <Plus size={18} aria-hidden /> Add a requirement
      </button>
    </div>
  );
}
