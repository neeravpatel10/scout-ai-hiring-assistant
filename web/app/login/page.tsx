"use client";
import { useState, type FormEvent } from "react";
import { CheckCircle2, Loader2, LogIn, Quote, ShieldCheck } from "@/components/icons";
import { LogoMark } from "@/components/logo";
import { buttonClass } from "@/components/action";
import { ErrorBox } from "@/components/common";
import { api } from "@/lib/api";
import { message, useApi } from "@/lib/use-api";
import { DemoLogins } from "./demo-logins";

const POINTS = [
  { Icon: Quote, text: "Every verdict comes with a quote, checked in the resume" },
  { Icon: CheckCircle2, text: "Code ranks: a Match % you can recompute by hand" },
  { Icon: ShieldCheck, text: "Real resumes stay on a local model; a person approves every email" },
];
const FIELD = "w-full rounded-xl border border-input bg-card px-3 py-2.5 focus-visible:border-primary";

/** Back to where the person was going (only a path on this site, never another origin). */
function afterLogin() {
  const next = new URLSearchParams(window.location.search).get("next") ?? "/";
  window.location.assign(next.startsWith("/") && !next.startsWith("//") ? next : "/");
}

export default function Login() {
  const demo = useApi("demo-users", api.demoUsers);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function signIn(user: string, pass: string) {
    setBusy(true);
    setError(undefined);
    try {
      await api.login(user, pass);
      afterLogin();
    } catch (e) {
      setError(message(e));
      setBusy(false);
    }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); signIn(username.trim(), password); };

  return (
    <main className="grid min-h-screen lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      {/* left: a calm teal panel with the mark and the one-line value */}
      <section className="flex flex-col justify-between bg-primary px-10 py-12 text-primary-foreground dark:bg-primary-soft dark:text-foreground">
        <div className="flex items-center gap-3">
          <span className="rounded-[11px] ring-2 ring-primary-foreground/40"><LogoMark size={40} /></span>
          <span className="font-[family-name:var(--font-heading)] text-3xl font-extrabold tracking-tight">Scout</span>
        </div>
        <div className="my-12 max-w-md">
          <h1 className="text-4xl font-bold leading-tight">Evidence-first hiring, with a human in charge.</h1>
          <ul className="mt-8 space-y-4 text-lg">
            {POINTS.map(({ Icon, text }) => (
              <li key={text} className="flex items-start gap-3"><Icon size={24} className="mt-0.5 opacity-90" /> {text}</li>
            ))}
          </ul>
        </div>
        <p className="text-sm opacity-85">A demo with synthetic sample data. Real applicants&apos; resumes are scored on this machine only.</p>
      </section>
      {/* right: the form and the demo accounts */}
      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-xl space-y-8">
          <form onSubmit={submit} className="space-y-4">
            <div>
              <h2 className="text-2xl font-bold">Sign in</h2>
              <p className="text-muted-foreground">With your Scout account, or pick a demo account below.</p>
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold" htmlFor="username">Username</label>
              <input id="username" className={FIELD} autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold" htmlFor="password">Password</label>
              <input id="password" type="password" className={FIELD} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            {error && <ErrorBox error={error} />}
            <button type="submit" className={`${buttonClass("primary")} w-full`} disabled={busy || !username.trim() || !password}>
              {busy ? <Loader2 size={20} className="animate-spin" /> : <LogIn size={20} />} Sign in
            </button>
          </form>
          {demo.data && demo.data.length > 0 && <DemoLogins users={demo.data} busy={busy} onPick={(u) => signIn(u.username, u.password)} />}
        </div>
      </div>
    </main>
  );
}
