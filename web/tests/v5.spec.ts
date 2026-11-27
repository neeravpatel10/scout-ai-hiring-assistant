import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { loaded, login, seed } from "./helpers";

// v5: the redesigned Overview, the theme toggle, and Heroicons only (no lucide left anywhere).
test.beforeAll(async ({ request }) => {
  await seed(request);
  await request.post("/api/applications/A-07/drafts", { data: { kind: "invite" } }); // something waits for approval
});

test("the Overview: greeting, four KPIs, pipeline, job cards, needs you, recent activity", async ({ page }) => {
  await login(page);
  await page.goto("/");
  await loaded(page);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^Good (morning|afternoon|evening), Ananya$/);
  await expect(page.getByText(/emails? waits? for your approval/).first()).toBeVisible();
  for (const kpi of ["Open jobs", "Applicants", "Waiting for approval", "Live watcher"]) {
    await expect(page.locator("main").getByText(kpi, { exact: true }).first()).toBeVisible();
  }
  await expect(page.getByRole("heading", { name: "Pipeline across jobs" })).toBeVisible();
  await expect(page.getByRole("list", { name: "Jobs" }).getByRole("link", { name: "View ranking" }).first()).toBeVisible();
  const needs = page.getByRole("list", { name: "Needs you" });
  await expect(needs).toContainText(/wait for your approval/);
  await needs.getByRole("link", { name: /Review/ }).click();
  await expect(page).toHaveURL(/\/approvals$/);
  await page.goto("/");
  await expect(page.getByRole("list", { name: "Recent activity" }).getByRole("listitem").first()).toBeVisible();
});

test("the theme toggle switches light ↔ dark and back", async ({ page }) => {
  await login(page);
  const html = page.locator("html");
  await expect(html).not.toHaveClass(/dark/);
  await page.getByRole("button", { name: "Toggle dark mode" }).click();
  await expect(html).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Toggle dark mode" }).click();
  await expect(html).not.toHaveClass(/dark/);
});

test("no lucide import remains: Heroicons only", () => {
  const root = path.resolve(__dirname, "..");
  const files: string[] = [];
  const walk = (dir: string) => {
    for (const f of readdirSync(dir)) {
      const p = path.join(dir, f);
      if (statSync(p).isDirectory()) walk(p);
      else if (/\.(tsx?|mjs)$/.test(f)) files.push(p);
    }
  };
  ["app", "components", "lib", "hooks"].forEach((d) => walk(path.join(root, d)));
  const offenders = files.filter((f) => /from\s+["']lucide-react["']/.test(readFileSync(f, "utf8")));
  expect(offenders).toEqual([]);
  expect(JSON.parse(readFileSync(path.join(root, "package.json"), "utf8")).dependencies).not.toHaveProperty("lucide-react");
});

test("the breadcrumb shows a job's title, and the Overview counts today's arrivals", async ({ page }) => {
  await login(page);
  await page.goto("/jobs/data_analyst");
  await loaded(page);
  const crumbs = page.getByRole("navigation", { name: "Breadcrumb" });
  await expect(crumbs).toContainText("Data Analyst");
  await expect(crumbs).not.toContainText("data_analyst");
  await page.goto("/");
  await loaded(page);
  await expect(page.locator("main").getByText(/^\+\d+ today$/).first()).toBeVisible(); // the seed arrived today
});
