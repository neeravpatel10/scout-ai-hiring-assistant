"use client";
import { useState } from "react";
import { AlertTriangle, Save } from "lucide-react";
import { toast } from "sonner";
import { ActionButton, Async } from "@/components/action";
import { SETTINGS_CHANGED } from "@/components/header";
import { PageTitle, Panel } from "@/components/common";
import { api } from "@/lib/api";
import { useIsRecruiter } from "@/lib/auth";
import type { ModelConfig, OllamaList, Provider, Slot, SlotPair } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { KeysPanel } from "./keys-panel";
import { SlotEditor } from "./slot-editor";

function Form({ saved, providers, ollama, onSaved }: { saved: ModelConfig; providers: Provider[]; ollama?: OllamaList; onSaved: () => void }) {
  const [chat, setChat] = useState<SlotPair>(saved.chat);
  const [embed, setEmbed] = useState<SlotPair>(saved.embed);
  const [accept, setAccept] = useState(false);
  const liveCloud = [chat.live, embed.live].map((s) => providers.find((p) => p.id === s.provider)).find((p) => p && !p.local);
  const needsOptIn = liveCloud && !saved.live_cloud_optin[liveCloud.id];
  const embedChanged = (s: Slot, t: Slot) => s.provider !== t.provider || s.model !== t.model;
  const reembed = embedChanged(embed.sample, saved.embed.sample) || embedChanged(embed.live, saved.embed.live);

  const optIn = liveCloud && (
    <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 p-3 text-amber-900 dark:bg-amber-950 dark:text-amber-200">
      <p className="flex items-center gap-2 font-semibold"><AlertTriangle size={18} aria-hidden /> {liveCloud.label} is a cloud provider.</p>
      {needsOptIn ? (
        <label className="mt-2 flex items-start gap-2">
          <input type="checkbox" className="mt-1 size-5 accent-primary" checked={accept} onChange={(e) => setAccept(e.target.checked)} />
          I accept that real applicants&apos; resumes are sent to {liveCloud.label}.
        </label>
      ) : <p className="mt-1 text-sm">Accepted by {saved.live_cloud_optin[liveCloud.id].by} on {saved.live_cloud_optin[liveCloud.id].at}.</p>}
    </div>
  );
  const slot = (kind: "chat" | "embed", which: "sample" | "live", pair: SlotPair, setPair: (p: SlotPair) => void) => (
    <SlotEditor kind={kind} slot={pair[which]} providers={providers} ollama={ollama}
      title={which === "sample" ? "Sample data" : "Live resumes"}
      hint={which === "sample" ? "Synthetic applications: any provider." : "Real applicants: a local model (Ollama) unless you opt in."}
      onChange={(s) => setPair({ ...pair, [which]: s })} cloudWarning={which === "live" ? optIn : undefined} />
  );

  return (
    <div className="space-y-6">
      <Panel title="Chat model"><div className="grid gap-4 lg:grid-cols-2">{slot("chat", "sample", chat, setChat)}{slot("chat", "live", chat, setChat)}</div></Panel>
      <Panel title="Embeddings (resume search)">
        <div className="grid gap-4 lg:grid-cols-2">{slot("embed", "sample", embed, setEmbed)}{slot("embed", "live", embed, setEmbed)}</div>
        {reembed && <p className="mt-3 text-amber-800 dark:text-amber-300">A new embedding model rebuilds the resume store: {saved.resumes_to_embed} resumes embedded again (batched calls).</p>}
      </Panel>
      <ActionButton label="Save model settings" variant="primary" recruiterOnly icon={<Save size={18} aria-hidden />} disabled={!!needsOptIn && !accept}
        run={async () => { await api.saveModelConfig(chat, embed, accept); window.dispatchEvent(new Event(SETTINGS_CHANGED)); toast.success("Model settings saved: in use from the next call."); }}
        onDone={onSaved} />
    </div>
  );
}

/** Settings → Models: bring your own provider, model and key (recruiter only; the API refuses anyone else). */
export default function Models() {
  const recruiter = useIsRecruiter();
  const providers = useApi("providers", api.providers);
  const config = useApi("model-config", api.modelConfig);
  const ollama = useApi("ollama", api.ollamaModels);
  if (!recruiter) return <><PageTitle title="Models & keys" /><Panel>Model settings are recruiter only.</Panel></>;

  return (
    <>
      <PageTitle title="Models & keys" sub="Choose the provider and model for each job Scout does. Any LangChain provider that is installed works." />
      {config.data?.forced && <p className="mb-4 rounded-lg border border-border bg-muted px-4 py-3">{config.data.forced}</p>}
      {ollama.data && !ollama.data.running && <p className="mb-4 text-amber-800 dark:text-amber-300">Ollama is not running on this machine: live resumes cannot be scored until it is ({ollama.data.error}).</p>}
      <Async q={config} what="Loading the model settings">
        {(saved) => (
          <Async q={providers} what="Loading the providers">
            {(list) => (
              <div className="space-y-6">
                {/* a new saved config remounts the form with it */}
                <Form key={JSON.stringify(saved)} saved={saved} providers={list} ollama={ollama.data} onSaved={config.reload} />
                <KeysPanel providers={list} onDone={providers.reload} />
              </div>
            )}
          </Async>
        )}
      </Async>
    </>
  );
}
