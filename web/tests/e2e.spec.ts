import { expect, test } from "@playwright/test";
import { FULL_EMAIL, loaded, login, PHONE, seed, watchErrors } from "./helpers";

// The recruiter's flows, against the API in fake mode (no model calls) on a fresh workspace.
test.beforeAll(async ({ request }) => seed(request));
test.beforeEach(async ({ page }) => login(page, "Recruiter"));

const PAGES = ["/", "/inbox", "/jobs", "/jobs/new", "/jobs/data_analyst", "/applications/A-01", "/compare",
  "/approvals", "/export", "/audit", "/settings/gmail", "/jobs/data_analyst/board", "/settings/models", "/settings/templates", "/bias"];

for (const path of PAGES) {
  test(`${path} loads with no console errors and no full email or phone`, async ({ page }) => {
    const errors = watchErrors(page);
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await loaded(page);
    const text = await page.locator("body").innerText();
    expect(text).not.toMatch(FULL_EMAIL);
    expect(text).not.toMatch(PHONE);
    expect(errors).toEqual([]);
  });
}

test("the profile shows checked quotes", async ({ page }) => {
  await page.goto("/applications/A-01");
  await loaded(page);
  await expect(page.getByRole("heading", { name: "Must-haves (gates)" })).toBeVisible();
  await expect(page.getByText(/Quote checked: found in the application/).first()).toBeVisible();
  await expect(page.getByRole("list", { name: "Must-haves (gates)" }).getByRole("listitem")).toHaveCount(3);
});

test("approve flow: draft an invite on a profile, approve it in Approvals", async ({ page }) => {
  await page.goto("/applications/A-03");
  await loaded(page);
  await page.getByRole("button", { name: "Draft an invite" }).click();
  const said = page.getByRole("status").filter({ hasText: "waits in Approvals" });
  await expect(said).toBeVisible();
  const draftId = (await said.innerText()).match(/D-\d+/)![0];

  await page.goto("/approvals");
  await loaded(page);
  const card = page.getByTestId(`draft-${draftId}`);
  await expect(card).toContainText("A-03");
  await expect(card).toContainText("***@"); // the recipient is masked
  await card.getByRole("button", { name: "Approve" }).click();
  await expect(card).toHaveCount(0);
  await expect(page.getByRole("table", { name: "Decided drafts" }).getByRole("row").filter({ hasText: draftId })).toBeVisible();
});

test("move a stage: rejected needs a reason", async ({ page }) => {
  await page.goto("/applications/A-05");
  await loaded(page);
  await page.getByLabel("Move to").selectOption("rejected");
  const move = page.getByRole("button", { name: "Move", exact: true });
  await expect(move).toBeDisabled(); // no reason yet
  await page.getByLabel("Reason (required)").selectOption("weaker than shortlist");
  await move.click();
  const moved = page.getByRole("list", { name: "Stage history" }).getByRole("listitem").filter({ hasText: "weaker than shortlist" });
  await expect(moved).toContainText("rejected");
  await expect(moved).toContainText("ananya"); // the actor
});

test("add a job: draft, edit the requirements, confirm", async ({ page }) => {
  // letters only: the API masks any long run of digits as a phone number, ids included
  const title = `E2E Barista ${Math.random().toString(36).replace(/[^a-z]/g, "").slice(0, 6)}`;
  await page.goto("/jobs/new");
  await page.getByLabel("Paste it").fill("Barista, Bengaluru. Required: 2+ years making espresso. Nice to have: latte art.");
  await page.getByRole("button", { name: /Draft the job/ }).click();
  await expect(page.getByLabel("Title")).toBeVisible();
  await page.getByLabel("Title").fill(title);
  await page.getByRole("button", { name: "Add a requirement" }).click();
  await page.getByLabel("Requirement 1", { exact: true }).fill("2+ years making espresso");
  await page.getByLabel("Must-have 1").check();
  await page.getByLabel("Weight 1").selectOption("3");
  await page.getByRole("button", { name: "Add a requirement" }).click();
  await page.getByLabel("Requirement 2", { exact: true }).fill("latte art");
  await page.getByRole("button", { name: "Confirm and open the job" }).click();
  await expect(page).toHaveURL(/\/jobs\/e2e_barista/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Ranking: ${title}`);
});
