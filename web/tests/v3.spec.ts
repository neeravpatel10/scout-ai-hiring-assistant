import { expect, test } from "@playwright/test";
import { loaded, login, seed } from "./helpers";

// v3: the login page, the hiring manager's limits, the compare table, and Match % with its breakdown.
test.beforeAll(async ({ request }) => {
  await seed(request); // signed in as the recruiter
  expect((await request.post("/api/applications/A-07/drafts", { data: { kind: "invite" } })).ok()).toBeTruthy(); // one pending
});

test("signed out: every page goes to /login, a bad password is refused, a demo button signs in, Log out signs out", async ({ page }) => {
  await page.goto("/jobs");
  await expect(page).toHaveURL(/\/login\?next=%2Fjobs/);
  await expect(page.getByRole("heading", { name: "Demo logins" })).toBeVisible();
  await page.getByLabel("Username").fill("ananya");
  await page.getByLabel("Password").fill("wrong-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.locator("main").getByRole("alert")).toBeVisible();
  await page.getByRole("button", { name: /Sign in as .*\(Recruiter\)/ }).click();
  await expect(page).toHaveURL(/\/jobs$/); // back where the person was going
  await expect(page.getByTestId("current-user")).toContainText("Recruiter");
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL(/\/login/);
  await page.goto("/");
  await expect(page).toHaveURL(/\/login/);
});

test("a hiring manager: approve disabled, no job or erase controls, stages only up to interview, notes allowed", async ({ page }) => {
  await login(page, "Hiring manager");
  await page.goto("/approvals");
  await loaded(page);
  const approve = page.getByRole("button", { name: "Approve" });
  expect(await approve.count()).toBeGreaterThan(0);
  for (const button of await approve.all()) await expect(button).toBeDisabled();
  await page.goto("/jobs");
  await loaded(page);
  await expect(page.getByRole("link", { name: "Add a job" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Close" }).first()).toBeDisabled();

  await page.goto("/applications/A-01");
  await loaded(page);
  await expect(page.getByRole("heading", { name: "Erase this candidate" })).toHaveCount(0);
  const options = await page.getByLabel("Move to").locator("option").allTextContents();
  expect(options).not.toContain("rejected");
  expect(options).toContain("interview");
  await page.getByLabel(/Add a note/).fill("Manager: strong on SQL.");
  await page.getByRole("button", { name: "Save note" }).click();
  await expect(page.getByText("Manager: strong on SQL.")).toBeVisible();
  // the API refuses what the UI hides
  expect((await page.request.post("/api/screen", { data: {} })).status()).toBe(403);
});

test("Match % with its breakdown in the ranking, no model-score column", async ({ page }) => {
  await login(page);
  await page.goto("/jobs/data_analyst");
  await loaded(page);
  const ranked = page.getByRole("table", { name: "Ranked candidates" });
  await expect(ranked.getByRole("columnheader", { name: /Match %/ })).toBeVisible();
  await expect(ranked.getByRole("columnheader", { name: /model score/i })).toHaveCount(0);
  await expect(ranked.getByTestId("breakdown").first()).toHaveText(/^\d+\/\d+ must · \d+\/\d+ nice$/);
  await expect(page.getByText(/code score/i)).toHaveCount(0);
});

test("the profile explains the score: each requirement's points, the sum line, the AI's estimate apart", async ({ page }) => {
  await login(page);
  await page.goto("/applications/A-01");
  await loaded(page);
  await expect(page.getByRole("heading", { name: "How this score is calculated" })).toBeVisible();
  await expect(page.getByTestId("sum-line")).toHaveText(/^\d+ of \d+ points = \d+%$/);
  await expect(page.getByText("AI's own estimate (not used for ranking)")).toBeVisible();
});

test("compare: the top 3 side by side in rank order, then a question answered from the table", async ({ page }) => {
  await login(page);
  await page.goto("/compare");
  await loaded(page);
  const table = page.getByRole("table", { name: "Side-by-side comparison" });
  await expect(table.getByRole("columnheader")).toHaveCount(4); // the row-label column + 3 candidates
  await expect(table.getByRole("rowheader", { name: /Match %/ })).toBeVisible();
  await page.getByRole("button", { name: "Who is the weakest and why?" }).click();
  const answer = page.getByTestId("answer").last();
  await expect(answer).toContainText("answered by code");
});
