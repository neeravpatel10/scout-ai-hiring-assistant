"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { RECRUITER_ONLY, useIsRecruiter } from "@/lib/auth";
import { message, useApi } from "@/lib/use-api";

/** "Really send approved replies": off = outbox files only. Process-wide in the API, until it restarts. */
export function SendToggle({ onChange }: { onChange: () => void }) {
  const q = useApi("settings", api.settings);
  const [busy, setBusy] = useState(false);
  const recruiter = useIsRecruiter();
  const [error, setError] = useState<string>();
  const on = q.data?.send_mode === "gmail";

  async function flip() {
    setBusy(true);
    setError(undefined);
    try {
      await api.setSendMode(on ? "outbox" : "gmail");
      q.reload();
      onChange();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="flex items-center gap-4">
        <button type="button" role="switch" aria-checked={on} aria-label="Really send approved replies" onClick={flip} disabled={busy || !q.data || !recruiter} title={recruiter ? undefined : RECRUITER_ONLY}
          className={`relative h-8 w-14 shrink-0 rounded-full transition disabled:opacity-50 ${on ? "bg-warning" : "bg-input"}`}>
          <span className={`absolute top-1 size-6 rounded-full bg-card shadow transition-all ${on ? "left-7" : "left-1"}`} />
        </button>
        <span className="text-lg font-semibold">Really send approved replies: {on ? "On" : "Off"}</span>
      </div>
      <p className="mt-2 text-muted-foreground">
        Off = approved emails are only written to workspace/outbox/. On = they are also emailed through Gmail (only to
        applications that came from Gmail). It lasts until the API restarts; to make it the default, put SCOUT_SEND=gmail in .env.
      </p>
      {(error || q.error) && <p role="alert" className="mt-2 text-danger-ink">{error ?? q.error}</p>}
    </div>
  );
}
