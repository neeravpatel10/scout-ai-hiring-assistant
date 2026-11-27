"use client";
import { useState, type ReactNode } from "react";
import Link from "next/link";
import { ArrowDown, ArrowUp, ArrowUpDown, Search } from "@/components/icons";
import { Badge, Bar, LiveBadge } from "@/components/common";
import { MustMarks, StageBadge } from "@/components/marks";
import { Explained, MATCH_DEFINITION, MatchCell, REWARD_TIP, RISK_TIP } from "@/components/match";
import type { Card } from "@/lib/types";

type Key = "rank" | "name" | "score" | "risk" | "reward" | "notice_days" | "stage";
const value = (c: Card, k: Key) => (k === "name" ? c.name.toLowerCase() : c[k]) ?? Infinity; // a missing number sorts last

type Sort = { key: Key; up: boolean };

/** A column heading; with a key it sorts (click again to reverse). */
function Head({ k, sort, setSort, children }: { k?: Key; sort: Sort; setSort: (s: Sort) => void; children: ReactNode }) {
  if (!k) return <th className="py-3 pr-4 font-semibold first:pl-4">{children}</th>;
  const on = sort.key === k;
  const Icon = on ? (sort.up ? ArrowUp : ArrowDown) : ArrowUpDown;
  return (
    <th className="py-3 pr-4 font-semibold first:pl-4" aria-sort={on ? (sort.up ? "ascending" : "descending") : "none"}>
      <button type="button" className="inline-flex items-center gap-1 hover:text-foreground" onClick={() => setSort({ key: k, up: on ? !sort.up : true })}>
        {children} <Icon size={14} aria-hidden />
      </button>
    </th>
  );
}

/** The ranking as a data table: sort by any numeric column, filter by name, id or stage. Rank is always code's. */
export function RankedTable({ ranked }: { ranked: Card[] }) {
  const [sort, setSort] = useState<Sort>({ key: "rank", up: true });
  const h = { sort, setSort };
  const [filter, setFilter] = useState("");
  const f = filter.trim().toLowerCase();
  const rows = ranked
    .filter((c) => !f || `${c.name} ${c.app_id} ${c.stage}`.toLowerCase().includes(f))
    .sort((a, b) => {
      const x = value(a, sort.key), y = value(b, sort.key);
      const d = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y));
      return (Number.isNaN(d) ? 0 : d) * (sort.up ? 1 : -1); // Infinity - Infinity: two missing values are equal
    });

  return (
    <>
      <label className="mb-4 flex max-w-sm items-center gap-2 rounded-xl border border-input bg-card px-3 py-2 focus-within:border-primary">
        <Search size={16} className="text-muted-foreground" aria-hidden />
        <span className="sr-only">Filter candidates</span>
        <input className="w-full bg-transparent outline-none" placeholder="Filter by name, id or stage" value={filter} onChange={(e) => setFilter(e.target.value)} />
      </label>
      <div className="max-h-[70vh] overflow-auto rounded-xl border border-border">
        <table className="w-full text-left" aria-label="Ranked candidates">
          <thead className="sticky top-0 z-10 bg-subtle text-sm text-muted-foreground">
            <tr>
              <Head k="rank" {...h}>Rank</Head><Head k="name" {...h}>Candidate</Head>
              <Head k="score" {...h}><Explained label="Match %" tip={MATCH_DEFINITION} /></Head><Head {...h}>Must-haves</Head>
              <Head k="risk" {...h}><Explained label="Risk" tip={RISK_TIP} /></Head><Head k="reward" {...h}><Explained label="Reward" tip={REWARD_TIP} /></Head>
              <Head k="notice_days" {...h}>Notice (days)</Head><Head k="stage" {...h}>Stage</Head><Head {...h}>Flags</Head>
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.app_id} className="border-t border-border align-middle even:bg-subtle/50 hover:bg-primary-soft/50">
                <td className="py-3 pl-4 pr-4"><span className="grid size-9 place-items-center rounded-full bg-primary-soft font-bold text-primary tabular-nums">{c.rank}</span></td>
                <td className="pr-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <Link href={`/applications/${c.app_id}`} className="font-semibold hover:text-primary hover:underline">{c.name}</Link>
                    {c.live && <LiveBadge />}
                    <span className="font-mono text-sm text-muted-foreground">{c.app_id}</span>
                  </div>
                </td>
                <td className="pr-4"><MatchCell c={c} /></td>
                <td className="pr-4"><MustMarks must={c.must} /></td>
                <td className="pr-4"><Bar value={c.risk} max={10} label="Risk" tone="red" /></td>
                <td className="pr-4"><Bar value={c.reward} max={10} label="Reward" tone="green" /></td>
                <td className="pr-4 tabular-nums">{c.notice_days ?? "not stated"}</td>
                <td className="pr-4"><StageBadge stage={c.stage} /></td>
                <td className="py-2 pr-4 text-sm">
                  <div className="flex flex-wrap gap-1">
                    {c.stale && <Badge tone="amber">stale: re-screen</Badge>}
                    {c.flags.filter((x) => !x.startsWith("stale")).map((x) => <Badge key={x} tone="amber">{x}</Badge>)}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <p className="px-4 py-6 text-center text-muted-foreground">No one matches “{filter}”.</p>}
      </div>
    </>
  );
}
