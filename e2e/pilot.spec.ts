import { expect, test } from "@playwright/test";

test("queue lists all claims and opens claim detail", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(25);

  await page.getByRole("button", { name: "CLM-1001" }).click();
  await expect(
    page.getByRole("heading", { name: "Meridian Air cancellation notice" }),
  ).toBeVisible();
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
  await expect(page.getByText("Maya Patel", { exact: true })).toBeVisible();
  await expect(page.getByText(/CLM-0412/)).toBeVisible();
});

test("over-limit payout is blocked until handler signs off in the dashboard", async ({
  page,
  request,
}) => {
  const startRes = await request.post("/api/claims/CLM-1025/start");
  expect(startRes.ok()).toBe(true);

  const stepRes = await request.post("/api/claims/CLM-1025/steps", {
    data: { step_type: "tool", message: "Verified receipts against policy" },
  });
  expect(stepRes.ok()).toBe(true);

  const decRes = await request.post("/api/claims/CLM-1025/decision", {
    data: {
      decision: "approve",
      payout: 1500,
      reason: "Covered claim within plan limits.",
      policy_section: "Section 1: Trip Cancellation",
    },
  });
  expect(decRes.ok()).toBe(true);

  const blockedPay = await request.post("/api/claims/CLM-1025/pay", {
    data: { amount: 1500 },
  });
  expect(blockedPay.status()).toBe(403);

  await page.goto("/");
  await page.getByRole("button", { name: "CLM-1025" }).click();
  await expect(
    page.getByText("Verified receipts against policy"),
  ).toBeVisible();
  await expect(
    page.getByText("Blocked pending handler sign-off"),
  ).toBeVisible();

  await page.getByRole("button", { name: "Sign off and pay" }).click();
  await expect(page.getByText("Paid $1,500.00", { exact: true })).toBeVisible();
  await expect(page.getByText("HND-01", { exact: true })).toBeVisible();
});

test("agent instructions page is read only", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Agent instructions" }).click();

  await expect(
    page.getByRole("heading", { name: "Agent instructions" }),
  ).toBeVisible();
  await expect(page.getByText("Policy wording (v2026.1)")).toBeVisible();
  await expect(page.locator("input, textarea")).toHaveCount(0);
});
