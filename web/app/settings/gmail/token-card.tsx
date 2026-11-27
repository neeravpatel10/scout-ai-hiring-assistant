"use client";
import { useState } from "react";
import { CheckCircle2, LogIn } from "@/components/icons";
import { ActionButton } from "@/components/action";
import { Panel } from "@/components/common";
import { api } from "@/lib/api";
import type { GmailStatus } from "@/lib/types";

const LABEL = {
  read: ["Connect Gmail (read)", "Read new applications (gmail.readonly)"],
  send: ["Allow sending replies", "Send approved replies only (gmail.send). Optional: the outbox works without it."],
} as const;

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short", year: "numeric" });

/** One permission: connect (a Google sign-in tab opens on this machine), its status, and disconnect. */
export function TokenCard({ kind, s, onDone }: { kind: "read" | "send"; s: GmailStatus; onDone: () => void }) {
  const [sure, setSure] = useState(false);
  const t = s[kind];
  const [button, what] = LABEL[kind];
  return (
    <Panel title={button}>
      <p className="mb-3 text-muted-foreground">{what}</p>
      {t ? (
        <div className="space-y-2">
          <p className="flex items-center gap-2 font-medium text-success-ink">
            <CheckCircle2 size={20} aria-hidden />
            {kind === "read" ? `Connected: ${s.account_masked ?? "(address hidden)"}` : t.sending_allowed ? "Sending allowed" : "This token has no gmail.send scope"}
          </p>
          <p className="text-sm text-muted-foreground">
            The access token refreshes automatically{t.refresh ? "" : " (no refresh token: connect again)"}. While the Google app is in
            Testing, Google ends the sign-in after 7 days: <b>connect again on {day(t.sign_in_again)}</b>.
          </p>
          <label className="flex items-center gap-2">
            <input type="checkbox" className="size-5 accent-primary" checked={sure} onChange={(e) => setSure(e.target.checked)} /> Yes, remove this permission
          </label>
          <ActionButton recruiterOnly label="Disconnect" disabled={!sure} run={async () => { await api.gmailDisconnect(kind); }} onDone={onDone} />
        </div>
      ) : (
        <ActionButton recruiterOnly label={button} busyLabel="A Google sign-in tab opened in your browser. Sign in and click Allow (up to 3 minutes)…" variant="primary" icon={<LogIn size={18} aria-hidden />} disabled={!s.credentials}
          run={async () => { await api.gmailConnect(kind); return "Done."; }} onDone={onDone} />
      )}
      {!t && !s.credentials && <p className="mt-2 text-sm text-muted-foreground">Upload credentials.json first.</p>}
    </Panel>
  );
}
