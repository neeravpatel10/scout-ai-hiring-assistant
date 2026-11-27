"use client";
import { useId } from "react";
import { Plug } from "@/components/icons";
import { ActionButton } from "@/components/action";
import { Badge } from "@/components/common";
import { api } from "@/lib/api";
import type { OllamaList, Provider, Slot } from "@/lib/types";

const FIELD = "w-full rounded-lg border border-input bg-card px-3 py-2";

/** One slot (sample or live; chat or embeddings): provider, model, and the knobs that provider takes. */
export function SlotEditor({ title, hint, kind, slot, providers, ollama, onChange, cloudWarning }: {
  title: string; hint: string; kind: "chat" | "embed"; slot: Slot; providers: Provider[]; ollama?: OllamaList;
  onChange: (s: Slot) => void; cloudWarning?: React.ReactNode;
}) {
  const id = useId();
  const p = providers.find((x) => x.id === slot.provider);
  const suggestions = p?.id === "ollama" && ollama?.models.length ? ollama.models.map((m) => m.name) : (kind === "chat" ? p?.chat_models : p?.embed_models) ?? [];
  const set = (patch: Partial<Slot>) => onChange({ ...slot, ...patch });

  return (
    <div className="rounded-xl border border-border p-4" data-testid={`slot-${kind}-${title.toLowerCase().split(" ")[0]}`}>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <h3 className="text-lg font-semibold">{title}</h3>
        {p && <Badge tone={p.local ? "green" : "accent"}>{p.local ? "on this machine" : "cloud"}</Badge>}
      </div>
      <p className="mb-3 text-sm text-muted-foreground">{hint}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm font-medium">Provider
          <select className={FIELD} value={slot.provider}
            onChange={(e) => { const np = providers.find((x) => x.id === e.target.value); set({ provider: e.target.value, model: (kind === "chat" ? np?.chat_models[0] : np?.embed_models[0]) ?? "" }); }}>
            {providers.filter((x) => kind === "chat" || x.embed_models.length).map((x) => (
              <option key={x.id} value={x.id} disabled={!x.installed}>{x.label}{x.installed ? "" : " (not installed)"}</option>
            ))}
          </select>
        </label>
        <label className="text-sm font-medium">Model
          <input className={FIELD} list={`${id}-models`} value={slot.model} onChange={(e) => set({ model: e.target.value })} />
          <datalist id={`${id}-models`}>{suggestions.map((m) => <option key={m} value={m} />)}</datalist>
        </label>
        {kind === "chat" && (
          <label className="text-sm font-medium">Temperature (0 = the same answer every time; scoring uses 0)
            <input type="number" min={0} max={2} step={0.1} className={FIELD} value={slot.temperature} onChange={(e) => set({ temperature: Number(e.target.value) })} />
          </label>
        )}
        <label className="text-sm font-medium">Rate limit (requests per second; empty = none)
          <input type="number" min={0} step={0.05} className={FIELD} value={slot.rps ?? ""} onChange={(e) => set({ rps: e.target.value === "" ? null : Number(e.target.value) })} />
        </label>
        {p?.base_url && (
          <label className="text-sm font-medium sm:col-span-2">Base URL (optional: an OpenAI-compatible server, or another Ollama host)
            <input className={FIELD} value={slot.base_url ?? ""} placeholder="e.g. https://openrouter.ai/api/v1" onChange={(e) => set({ base_url: e.target.value || null })} />
          </label>
        )}
      </div>
      {p && !p.installed && <p className="mt-2 text-sm text-warning-ink">Not installed: <code>{p.pip}</code></p>}
      {cloudWarning}
      <div className="mt-3">
        <ActionButton label="Test connection" icon={<Plug size={18} aria-hidden />} disabled={!slot.model || !p?.installed}
          run={async () => {
            const r = await api.testModel({ provider: slot.provider, model: slot.model, kind, base_url: slot.base_url });
            if (!r.ok) throw new Error(r.error || "The test call failed.");
            return `Connected: answered in ${r.latency_ms} ms.`;
          }} />
      </div>
    </div>
  );
}
