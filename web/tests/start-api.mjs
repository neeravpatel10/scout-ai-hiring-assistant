// Starts the Scout API for the e2e run: SCOUT_MODEL=fake (no model calls), a FRESH workspace in web/.e2e/home and an
// empty secrets folder (no real Gmail tokens). Playwright starts and stops this process (playwright.config.ts).
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, rmSync } from "node:fs";
import path from "node:path";

const web = path.resolve(import.meta.dirname, "..");
const project = process.env.SCOUT_PROJECT_DIR ?? path.resolve(web, ".."); // the Scout folder that holds api/
const home = path.join(web, ".e2e", "home");
const secrets = path.join(web, ".e2e", "secrets");
rmSync(home, { recursive: true, force: true });
mkdirSync(home, { recursive: true });
mkdirSync(secrets, { recursive: true });

// Python: $SCOUT_PYTHON, else the nearest .venv at or above the project (a clone's own .venv, or the course repo's),
// else plain python, the same rule as start.ps1 / start.sh.
const exe = process.platform === "win32" ? path.join("Scripts", "python.exe") : path.join("bin", "python");
let python = process.env.SCOUT_PYTHON;
for (let dir = project; !python; dir = path.dirname(dir)) {
  if (existsSync(path.join(dir, ".venv", exe))) python = path.join(dir, ".venv", exe);
  else if (path.dirname(dir) === dir) python = process.platform === "win32" ? "python" : "python3";
}
const port = process.env.SCOUT_E2E_API_PORT ?? "8077";

const api = spawn(python, ["-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", port], {
  cwd: project,
  stdio: "inherit",
  env: { ...process.env, SCOUT_MODEL: "fake", SCOUT_HOME: home, SCOUT_SECRETS: secrets, SCOUT_SEND: "outbox" },
});
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => api.kill());
api.on("exit", (code) => process.exit(code ?? 0));
