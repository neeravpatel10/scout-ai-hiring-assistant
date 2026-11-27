import { defineConfig, devices } from "@playwright/test";

// The e2e run needs no model: the API runs with SCOUT_MODEL=fake on a fresh workspace in web/.e2e/ (tests/start-api.mjs).
// CORS allows only http://localhost:3000, so the web app must be served there.
const apiPort = process.env.SCOUT_E2E_API_PORT ?? "8077";
const apiUrl = `http://127.0.0.1:${apiPort}/api`;

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false, // one shared workspace: the flows run in order
  workers: 1,
  timeout: 60_000,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:3000",
    ...devices["Desktop Chrome"],
    viewport: { width: 1600, height: 1000 },
  },
  webServer: [
    {
      command: "node tests/start-api.mjs",
      url: `${apiUrl}/health`,
      env: { SCOUT_E2E_API_PORT: apiPort },
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      command: "npm run dev -- --port 3000",
      url: "http://localhost:3000",
      env: { NEXT_PUBLIC_API_URL: apiUrl },
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
  metadata: { apiUrl },
});
