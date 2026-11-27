import { expect, type APIRequestContext, type Page } from "@playwright/test";

// Everything goes through the web app's own /api rewrite, like the browser does (the session cookie is first-party).
export const FULL_EMAIL = /[A-Za-z0-9._%+-]*[A-Za-z0-9]@[A-Za-z0-9-]+\.[A-Za-z]{2,}/; // a mask (r***@x.com) does not match
export const PHONE = /\+?\d{2}[\s-]?\d{5}[\s-]?\d{5}|\b\d{10}\b/; // +91 98765 43210, 9876543210 (not timestamps)

/** Seed the fresh fake-mode workspace with the sample mailbox (0 calls) and screen it (fake model). Idempotent. */
export async function seed(request: APIRequestContext) {
  expect((await request.post("/api/auth/login", { data: { username: "ananya", password: "demo-recruiter" } })).ok()).toBeTruthy();
  expect((await request.post("/api/inbox/check", { data: { source: "sample" } })).ok()).toBeTruthy();
  expect((await request.post("/api/screen", { data: {} })).ok()).toBeTruthy(); // saved ones cost 0 calls
}

/** Sign in with a one-click demo button on the login page. */
export async function login(page: Page, who: "Recruiter" | "Hiring manager" = "Recruiter") {
  await page.goto("/login");
  await page.getByRole("button", { name: new RegExp(`Sign in as .*\\(${who}\\)`) }).click();
  await expect(page.getByTestId("current-user")).toContainText(who);
}

/** Console errors and uncaught page errors for one test. */
export function watchErrors(page: Page) {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  return errors;
}

/** The page's data has loaded and no error box shows (Next.js has its own route-announcer alert outside main). */
export async function loaded(page: Page) {
  await expect(page.locator("main h1")).toBeVisible({ timeout: 15_000 }); // main exists only once signed in
  await expect(page.getByRole("status").filter({ hasText: "Loading" })).toHaveCount(0, { timeout: 15_000 });
  await expect(page.locator("main").getByRole("alert")).toHaveCount(0);
}
