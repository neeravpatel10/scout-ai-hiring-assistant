import { expect, test, type Locator, type Page } from "@playwright/test";
import { loaded, login, seed } from "./helpers";

// v4: the pipeline board, the command palette, the templates editor, the models page, the bias check, dark mode.
test.beforeAll(async ({ request }) => seed(request));

/** dnd-kit listens to pointer events: press, move in steps past its 6 px threshold, release over the target. */
async function drag(page: Page, from: Locator, to: Locator) {
  const a = (await from.boundingBox())!, b = (await to.boundingBox())!;
  const y = a.y + a.height - 12; // the card's lower part: the name link on top doesn't start a drag
  await page.mouse.move(a.x + a.width / 2, y);
  await page.mouse.down();
  await page.mouse.move(a.x + a.width / 2 + 10, y + 10, { steps: 5 });
  await page.mouse.move(b.x + b.width / 2, b.y + 60, { steps: 15 });
  await page.mouse.up();
}

test("board: drag a card to another stage; rejected asks for a reason first", async ({ page }) => {
  await page.setViewportSize({ width: 2600, height: 1300 }); // all 9 columns on screen, so the mouse can reach them
  await login(page);
  await page.goto("/jobs/support_lead/board");
  await loaded(page);
  const card = page.getByTestId("column-new").locator("li").first();
  const id = (await card.getAttribute("data-testid"))!;
  await drag(page, card, page.getByTestId("column-screened"));
  await expect(page.getByTestId("column-screened").getByTestId(id)).toBeVisible();

  await page.getByLabel(/Show rejected/).check();
  const next = page.getByTestId("column-new").locator("li").first();
  const nextId = (await next.getAttribute("data-testid"))!;
  await drag(page, next, page.getByTestId("column-rejected"));
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("A reason is required");
  await expect(dialog.getByRole("button", { name: "Move" })).toBeDisabled();
  await dialog.getByLabel("Reason").selectOption("weaker than shortlist");
  await dialog.getByRole("button", { name: "Move" }).click();
  await expect(page.getByTestId("column-rejected").getByTestId(nextId)).toBeVisible();
});

test("command palette: Ctrl+K, search a candidate, Enter opens the profile", async ({ page }) => {
  await login(page);
  await page.keyboard.press("Control+k");
  const box = page.getByPlaceholder(/Search pages, jobs, candidates/);
  await expect(box).toBeVisible();
  await box.fill("Riya");
  await expect(page.getByRole("option", { name: /Riya Menon/ })).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/applications\/A-01$/);
});

test("templates: an unknown placeholder is refused, a chip inserts a known one, the preview fills it in", async ({ page }) => {
  await login(page);
  await page.goto("/settings/templates");
  await loaded(page);
  const body = page.getByLabel("Body");
  await body.fill("Hello {nickname}");
  await expect(page.locator("main").getByRole("alert")).toContainText(/nickname/);
  await body.fill("Hello ");
  await page.getByRole("button", { name: "{name}", exact: true }).click();
  await expect(body).toHaveValue("Hello {name}");
  await expect(page.getByTestId("preview")).toContainText("Hello Asha Rao");
  await page.getByRole("tab", { name: "ack" }).click();
  await expect(page.getByText("This template must keep")).toBeVisible();
});

test("models: providers and keys show; a cloud provider for live resumes needs the opt-in before saving", async ({ page }) => {
  await login(page);
  await page.goto("/settings/models");
  await loaded(page);
  await expect(page.getByRole("heading", { name: "API keys" })).toBeVisible();
  await expect(page.locator("main")).not.toContainText(/AIza|sk-[A-Za-z0-9]{8}/); // never a key, only ••••last4
  const live = page.getByTestId("slot-chat-live");
  await live.getByLabel("Provider").selectOption("google_genai");
  await expect(live).toContainText("is a cloud provider");
  const save = page.getByRole("button", { name: "Save model settings" });
  await expect(save).toBeDisabled();
  await live.getByLabel(/I accept that real applicants/).check();
  await expect(save).toBeEnabled();
});

test("bias check: the call count before running, then the summary of a fake-model run", async ({ page }) => {
  await login(page);
  await page.goto("/bias");
  await loaded(page);
  await expect(page.getByTestId("call-count")).toContainText("4 candidates × 2 pairs × 2 names = 16 model calls");
  await page.getByRole("button", { name: "Run the bias check" }).click();
  await expect(page.getByText("done", { exact: true })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("bias-summary")).toContainText("Max Δ Match %");
  await expect(page.getByRole("table", { name: "Name-swap results" }).getByRole("row")).toHaveCount(9); // header + 4 × 2
});

test("a hiring manager sees no recruiter-only settings; dark mode toggles", async ({ page }) => {
  await login(page, "Hiring manager");
  const nav = page.getByRole("navigation").or(page.locator("[data-sidebar=sidebar]")).first();
  await expect(nav.getByRole("link", { name: "Bias check" })).toHaveCount(0);
  await expect(nav.getByRole("link", { name: "Models & keys" })).toHaveCount(0);
  await page.goto("/settings/templates");
  await expect(page.getByText("Email templates are recruiter only.")).toBeVisible();
  await page.getByRole("button", { name: "Toggle dark mode" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
});
