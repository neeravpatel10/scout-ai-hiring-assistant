"use client";
import { useState, type FormEvent } from "react";
import { Compass, Loader2, LogIn } from "lucide-react";
import { buttonClass } from "@/components/action";
import { ErrorBox } from "@/components/ui";
import { api } from "@/lib/api";
import { message, useApi } from "@/lib/use-api";
import { DemoLogins } from "./demo-logins";

const FIELD = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2";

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
    <main className="mx-auto grid w-full max-w-5xl content-center gap-8 px-6 py-12 lg:grid-cols-2">
      <section>
        <h1 className="mb-2 flex items-center gap-3 text-4xl font-bold tracking-tight">
          <Compass className="text-accent" size={40} aria-hidden /> Scout
        </h1>
        <p className="mb-8 text-lg text-muted">The hiring assistant that shows its evidence. Code ranks, the AI reads, a person approves every email.</p>
        <form onSubmit={submit} className="rounded-xl border border-line bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-xl font-semibold">Sign in</h2>
          <label className="mb-1 block text-sm font-medium" htmlFor="username">Username</label>
          <input id="username" className={`${FIELD} mb-4`} autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} />
          <label className="mb-1 block text-sm font-medium" htmlFor="password">Password</label>
          <input id="password" type="password" className={`${FIELD} mb-5`} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <ErrorBox error={error} />}
          <button type="submit" className={`${buttonClass("primary")} w-full`} disabled={busy || !username.trim() || !password}>
            {busy ? <Loader2 size={18} className="animate-spin" aria-hidden /> : <LogIn size={18} aria-hidden />} Sign in
          </button>
        </form>
      </section>
      {demo.data && demo.data.length > 0 && <DemoLogins users={demo.data} busy={busy} onPick={(u) => signIn(u.username, u.password)} />}
    </main>
  );
}
