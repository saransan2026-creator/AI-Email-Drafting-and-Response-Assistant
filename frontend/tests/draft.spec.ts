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
  await expect(page.getByText("Draft saved. You can return using this page’s link.")).toBeVisible();

  await page.reload();
  await expect(page.getByRole("heading", { name: "Saved draft" })).toBeVisible();
  await expect(page.getByLabel("Subject")).toHaveValue(subject);
  await expect(page.getByLabel("Email body")).toHaveValue(body);
  await expect(page.getByLabel("Reply instructions")).toHaveValue(instructions);
  await expect(page.getByLabel("Tone")).toHaveValue("friendly");
  await expect(page.getByLabel("Response length")).toHaveValue("short");

  await page.getByRole("button", { name: "Edit draft" }).click();
  await page.getByLabel("Subject").fill(`${subject} updated`);
  await page.getByLabel("Reply instructions").fill("Ask for the revised timeline.");
  await page.getByLabel("Response length").selectOption("medium");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Draft updated.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Subject")).toHaveValue(`${subject} updated`);
  await expect(page.getByLabel("Reply instructions")).toHaveValue("Ask for the revised timeline.");
  await expect(page.getByLabel("Response length")).toHaveValue("medium");

  const freshPage = await browser.newPage();
  try {
    await freshPage.goto(page.url());
    await expect(freshPage.getByLabel("Subject")).toHaveValue(`${subject} updated`);
  } finally {
    await freshPage.close();
  }

  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Recent drafts" })).toBeVisible();
  await expect(page.getByRole("link", { name: `${subject} updated` })).toBeVisible();
});

test("keeps form entries when instructions are blank", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email body").fill("Hello there.");
  await page.getByLabel("Reply instructions").fill("   ");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Enter the incoming email and your reply instructions." })).toBeVisible();
  await expect(page.getByLabel("Email body")).toHaveValue("Hello there.");
});

test("dashboard and draft list show saved records", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Reply trends" })).toBeVisible();
  await page.getByRole("link", { name: "Drafts", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Drafts" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Pending", exact: true })).toBeVisible();
});

test("shows a clear message for a missing draft", async ({ page }) => {
  await page.goto("/drafts/00000000-0000-0000-0000-000000000000");
  await expect(page.getByRole("heading", { name: "Draft not found" })).toBeVisible();
});

test("shows reply progress and a retry state when generation fails", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email body").fill("Please confirm receipt of this email.");
  await page.getByLabel("Reply instructions").fill("Acknowledge receipt.");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page).toHaveURL(/\/drafts\/[0-9a-f-]{36}$/);

  let releaseRequest!: () => void;
  const holdRequest = new Promise<void>((resolve) => { releaseRequest = resolve; });
  let requests = 0;
  await page.route(/\/drafts\/[0-9a-f-]{36}$/, async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    requests += 1;
    await holdRequest;
    await route.abort("failed");
  });

  await page.getByRole("button", { name: "Generate reply" }).click();
  await expect(page.getByText("Generating your reply...")).toBeVisible();
  await expect(page.getByText("Ready to generate")).toBeHidden();
  await expect(page.getByRole("button", { name: "Generating…" })).toBeDisabled();
  releaseRequest();
  await expect(page.getByText("Reply not generated")).toBeVisible();
  await expect(page.getByRole("button", { name: "Try again" })).toBeEnabled();
  expect(requests).toBe(1);
});
