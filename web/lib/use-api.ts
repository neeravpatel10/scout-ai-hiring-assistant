"use client";
import { useEffect, useEffectEvent, useState } from "react";

export const STAGES = ["new", "screened", "shortlisted", "interview", "offer", "hired", "rejected", "withdrawn", "needs_human"];
export const REJECT_REASONS = ["missing must-have", "failed knockout", "weaker than shortlist", "position closed", "duplicate", "other"];

export function message(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/** Fetch on mount and whenever `key` changes; `reload()` fetches again and keeps the old data on screen meanwhile.
 *  `every` (ms) polls. Errors replace nothing: the last good data stays, the error shows beside it. */
export function useApi<R>(key: string, load: () => Promise<R>, every?: number) {
  const [state, setState] = useState<{ key?: string; data?: R; error?: string }>({});
  const [tick, setTick] = useState(0);
  const run = useEffectEvent(() => load());

  useEffect(() => {
    let alive = true;
    const go = () =>
      run().then(
        (data) => alive && setState({ key, data }),
        (error) => alive && setState((s) => ({ key, data: s.key === key ? s.data : undefined, error: message(error) })),
      );
    go();
    const timer = every ? setInterval(go, every) : undefined;
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [key, tick, every]);

  const fresh = state.key === key; // data from another id must not show while the new one loads
  return {
    data: fresh ? state.data : undefined,
    error: fresh ? state.error : undefined,
    loading: !fresh || (state.data === undefined && state.error === undefined),
    reload: () => setTick((t) => t + 1),
  };
}
