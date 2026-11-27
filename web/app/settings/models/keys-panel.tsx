"use client";
import { useState } from "react";
import { KeyRound, Trash2 } from "@/components/icons";
import { ActionButton } from "@/components/action";
import { Badge, Panel } from "@/components/common";
import { api } from "@/lib/api";
import type { Provider } from "@/lib/types";

/** One provider's key: only "set ••••1234" ever comes back from the API, never the key itself. */
function KeyRow({ p, onDone }: { p: Provider; onDone: () => void }) {
  const [key, setKey] = useState("");
  return (
    <li className="flex flex-wrap items-center gap-3 border-t border-border py-3 first:border-t-0" data-testid={`key-${p.id}`}>
      <span className="w-40 font-semibold">{p.label}</span>
      {p.key.set
        ? <Badge tone="green">set ••••{p.key.last4}{p.key.source === "env" ? " (environment variable)" : ""}</Badge>
        : <Badge tone="gray">no key</Badge>}
      {!p.installed && <span className="text-sm text-warning-ink">not installed: <code>{p.pip}</code></span>}
      <label className="sr-only" htmlFor={`key-${p.id}`}>{p.label} API key</label>
      <input id={`key-${p.id}`} type="password" autoComplete="off" spellCheck={false} placeholder="Paste a new key"
        className="min-w-56 flex-1 rounded-lg border border-input bg-card px-3 py-2 font-mono" value={key} onChange={(e) => setKey(e.target.value)} />
      <ActionButton label="Save key" variant="primary" icon={<KeyRound size={18} aria-hidden />} disabled={!key.trim()}
        run={async () => { const s = await api.saveKey(p.id, key.trim()); setKey(""); return `Saved (••••${s.last4}).`; }} onDone={onDone} />
      {p.key.set && p.key.source !== "env" && (
        <ActionButton label="Delete" icon={<Trash2 size={18} aria-hidden />}
          run={async () => { await api.deleteKey(p.id); return "Deleted."; }} onDone={onDone} />
      )}
    </li>
  );
}

export function KeysPanel({ providers, onDone }: { providers: Provider[]; onDone: () => void }) {
  return (
    <Panel title="API keys">
      <p className="mb-2 text-muted-foreground">
        Saved on this machine in <code>scout_keys.json</code> (git-ignored). An environment variable with the same key wins.
        Keys are never shown again: only the last 4 characters.
      </p>
      <ul>{providers.filter((p) => p.needs_key).map((p) => <KeyRow key={p.id} p={p} onDone={onDone} />)}</ul>
    </Panel>
  );
}
