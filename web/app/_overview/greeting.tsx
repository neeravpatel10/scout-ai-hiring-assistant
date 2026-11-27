"use client";
import { useUser } from "@/lib/auth";

function partOfDay(h: number) {
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

/** "Good afternoon, Ananya" + today's date + one line about what waits. */
export function Greeting({ summary }: { summary: string }) {
  const user = useUser();
  const now = new Date();
  const first = user?.display_name.replace(/\s*\(.*\)/, "").split(" ")[0];
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-[2rem] font-bold">{partOfDay(now.getHours())}{first ? `, ${first}` : ""}</h1>
        <p className="mt-1 text-muted-foreground">{summary}</p>
      </div>
      <p className="text-sm font-semibold text-muted-foreground">
        {now.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}
      </p>
    </div>
  );
}
