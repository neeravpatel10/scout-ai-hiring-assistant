import { defineConfig, devices } from "@playwright/test";

// The e2e run needs no model: the API runs with SCOUT_MODEL=fake on a fresh workspace in web/.e2e/ (tests/start-api.mjs).
// Its own ports (API 8091, web 3100), never the ones a running Scout uses (8077, 3000): a reused server would be
// tested, and changed, instead of the throwaway one.
const apiPort = process.env.SCOUT_E2E_API_PORT ?? "8091";
const webPort = process.env.SCOUT_E2E_WEB_PORT ?? "3100";
if (["8077", "8000"].includes(apiPort) || webPort === "3000") throw new Error("e2e must not use a running Scout's ports");

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false, // one shared workspace: the flows run in order
  workers: 1,
  timeout: 60_000,
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${webPort}`,
    ...devices["Desktop Chrome"],
    viewport: { width: 1600, height: 1000 },
  },
  webServer: [
    {
      command: "node tests/start-api.mjs",
      url: `http://127.0.0.1:${apiPort}/api/health`,
      env: { SCOUT_E2E_API_PORT: apiPort },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      // a production build in its own folder (.e2e/next), so a `next dev` running in this folder is not disturbed
      command: `node tests/start-web.mjs ${webPort}`,
      url: `http://localhost:${webPort}/login`,
      env: { SCOUT_API_PORT: apiPort },
      reuseExistingServer: false,
      timeout: 240_000,
    },
  ],
});
