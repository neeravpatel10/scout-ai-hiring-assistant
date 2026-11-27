/** Scout's mark: a teal rounded square with a check inside a scope ring (evidence, checked). Plus the wordmark. */
export function LogoMark({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden className="shrink-0">
      <rect width="32" height="32" rx="9" className="fill-primary" />
      <circle cx="16" cy="16" r="8.5" fill="none" strokeWidth="2.5" className="stroke-primary-foreground" opacity="0.55" />
      <path d="M11.5 16.3l3 3 6-6.3" fill="none" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" className="stroke-primary-foreground" />
    </svg>
  );
}

export function Logo({ size = 32 }: { size?: number }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <LogoMark size={size} />
      <span className="font-[family-name:var(--font-heading)] text-2xl font-extrabold tracking-tight">Scout</span>
    </span>
  );
}
