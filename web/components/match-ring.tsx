/** Match % as a ring (teal on a warm track), the number in the middle. Decorative: the number is real text. */
export function MatchRing({ value, size = 104 }: { value: number | null; size?: number }) {
  const r = 42, c = 2 * Math.PI * r, v = value ?? 0;
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg viewBox="0 0 100 100" className="size-full -rotate-90" aria-hidden>
        <circle cx="50" cy="50" r={r} fill="none" strokeWidth="9" className="stroke-subtle" />
        <circle cx="50" cy="50" r={r} fill="none" strokeWidth="9" strokeLinecap="round" className="stroke-primary"
          strokeDasharray={`${(v / 100) * c} ${c}`} />
      </svg>
      <span className="absolute inset-0 grid place-items-center text-center leading-none">
        <span><b className="text-xl tabular-nums">{value === null ? "–" : `${value}%`}</b><span className="block text-xs font-semibold text-muted-foreground">Match</span></span>
      </span>
    </div>
  );
}
