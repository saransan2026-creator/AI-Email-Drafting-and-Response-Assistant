import { expect, test } from "@playwright/test";

test("saves a draft and retrieves it after refresh and from a fresh session", async ({ page, browser }) => {
  const subject = `Project timeline ${Date.now()}`;
  const body = "Could you confirm the project timeline?\n\nThanks, Sam";
  const instructions = "Acknowledge the request without confirming a date.";

  await page.goto("/");
  await page.getByLabel("Subject").fill(subject);
  await page.getByLabel("Email body").fill(body);
  await page.getByLabel("Reply instructions").fill(instructions);
  await page.getByLabel("Tone", { exact: true }).selectOption("friendly");
  await page.getByLabel("Response length").selectOption("short");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page).toHaveURL(/\/drafts\/[0-9a-f-]{36}$/);
  await expect(page.getByRole("heading", { name: "Saved draft" })).toBeVisible();

  await page.reload();
  await expect(page.getByText(subject, { exact: true })).toBeVisible();
  await expect(page.getByText(body, { exact: true })).toBeVisible();
  await expect(page.getByText(instructions, { exact: true })).toBeVisible();
  await expect(page.getByText("friendly", { exact: true })).toBeVisible();
  await expect(page.getByText("short", { exact: true })).toBeVisible();

  const freshPage = await browser.newPage();
  try {
    await freshPage.goto(page.url());
    await expect(freshPage.getByText(subject, { exact: true })).toBeVisible();
  } finally {
    await freshPage.close();
  }
});

test("keeps form entries when instructions are blank", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email body").fill("Hello there.");
  await page.getByLabel("Reply instructions").fill("   ");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Enter the incoming email and your reply instructions." })).toBeVisible();
  await expect(page.getByLabel("Email body")).toHaveValue("Hello there.");
});

test("shows a clear message for a missing draft", async ({ page }) => {
  await page.goto("/drafts/00000000-0000-0000-0000-000000000000");
  await expect(page.getByRole("heading", { name: "Draft not found" })).toBeVisible();
});
