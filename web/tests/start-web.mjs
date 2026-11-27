// Builds and serves the web app for the e2e run in its own folder (.e2e/next, via SCOUT_NEXT_DIST), so a `next dev`
// already running in web/ keeps its files. SCOUT_API_PORT (from playwright.config.ts) points the /api rewrite at the
// throwaway API. Playwright starts and stops this process.
import { spawn, spawnSync } from "node:child_process";
import path from "node:path";

const web = path.resolve(import.meta.dirname, "..");
const next = path.join(web, "node_modules", "next", "dist", "bin", "next");
const port = process.argv[2] ?? "3100";
const env = { ...process.env, SCOUT_NEXT_DIST: ".e2e/next" };

const build = spawnSync(process.execPath, [next, "build"], { cwd: web, env, stdio: "inherit" });
if (build.status !== 0) process.exit(build.status ?? 1);

const server = spawn(process.execPath, [next, "start", "--port", port], { cwd: web, env, stdio: "inherit" });
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => server.kill());
server.on("exit", (code) => process.exit(code ?? 0));
