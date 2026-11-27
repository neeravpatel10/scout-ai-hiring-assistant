import Link from "next/link";
import { KanbanSquare, ListOrdered } from "@/components/icons";

/** Ranking | Board for one job. */
export function JobTabs({ id, on }: { id: string; on: "ranking" | "board" }) {
  const tab = (active: boolean) =>
    `inline-flex items-center gap-2 rounded-md px-3 py-1.5 font-medium ${active ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"}`;
  return (
    <nav aria-label="Job views" className="inline-flex gap-1 rounded-lg bg-muted p-1">
      <Link href={`/jobs/${id}`} className={tab(on === "ranking")} aria-current={on === "ranking" ? "page" : undefined}>
        <ListOrdered size={18} aria-hidden /> Ranking
      </Link>
      <Link href={`/jobs/${id}/board`} className={tab(on === "board")} aria-current={on === "board" ? "page" : undefined}>
        <KanbanSquare size={18} aria-hidden /> Board
      </Link>
    </nav>
  );
}
