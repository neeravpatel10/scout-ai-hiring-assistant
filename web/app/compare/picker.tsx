import type { Card } from "@/lib/types";

/** Candidates to compare, as toggle chips (ranked ones first, in rank order). */
export function Picker({ cards, ids, onChange }: { cards: Card[]; ids: string[]; onChange: (ids: string[]) => void }) {
  if (!cards.length) return <p className="text-muted-foreground">Nobody has applied to this job yet.</p>;
  const order = (next: string[]) => cards.map((c) => c.app_id).filter((id) => next.includes(id)); // keep rank order
  return (
    <fieldset>
      <legend className="mb-2 font-medium">Candidates <span className="font-normal text-muted-foreground">(default: the top 3)</span></legend>
      <div className="flex flex-wrap gap-2">
        {cards.map((c) => {
          const on = ids.includes(c.app_id);
          return (
            <label key={c.app_id}
              className={`flex cursor-pointer items-center gap-2 rounded-full border px-3 py-1.5 transition ${on ? "border-primary bg-primary-soft text-primary" : "border-input bg-card hover:bg-muted"}`}>
              <input type="checkbox" className="size-4 accent-primary" checked={on}
                onChange={() => onChange(order(on ? ids.filter((i) => i !== c.app_id) : [...ids, c.app_id]))} />
              <span className="font-medium">{c.name}</span>
              <span className="font-mono text-sm text-muted-foreground">{c.app_id}</span>
              <span className="text-sm text-muted-foreground">{c.rank ? `#${c.rank}` : "not ranked"}{c.score !== null ? ` · ${c.score}%` : ""}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
