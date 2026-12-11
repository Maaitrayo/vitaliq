import { expect, test } from "@playwright/test";

test("Sleep and Overview agree on the wake date, including incomplete stages", async ({ page }) => {
  await page.goto("/?date=2026-12-08");
  const overview = page.locator(".sleep-overview");
  await expect(overview).toContainText("7h");
  await expect(overview).toContainText("30m");
  await overview.getByRole("link", { name: "View sleep trends" }).click();
  await expect(page).toHaveURL(/\/sleep\?date=2026-12-08$/);
  await expect(page.getByRole("heading", { name: "Sleep", level: 1 })).toBeVisible();
  await expect(page.getByRole("navigation").getByRole("link", { name: "Sleep" })).toHaveAttribute("aria-current", "page");
  const night = page.locator(".sleep-layout [data-slot='card']").first();
  await expect(night).toContainText("7h");
  await expect(night).toContainText("30m");
  await expect(night).toContainText("No continuous in-bed records cover this episode.");
  await expect(night.getByText("Nap · 30m asleep")).toBeVisible();
  await night.getByText("Timeline intervals and conflicts").click();
  await expect(night.getByText("Asleep, conflicting stages · Source conflict")).toBeVisible();
  await expect(page.getByText("3 observed nights.", { exact: false })).toBeVisible();
  await expect(page.getByText("Set a sleep target to see observed shortfall.")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("link", { name: "View this date in Overview" }).click();
  await expect(page).toHaveURL(/\/\?date=2026-12-08$/);
});

test("Sleep keeps missing nights separate from service errors", async ({ page }) => {
  await page.goto("/sleep?date=2026-12-07");
  await expect(page.getByText("No primary sleep episode on this wake date.")).toBeVisible();
  await page.getByText("Daily duration and timing variation").click();
  await expect(page.getByText("No primary sleep episode", { exact: true }).first()).toBeVisible();
  await page.getByLabel("Wake date").fill("2026-12-09");
  await page.getByRole("button", { name: "View date" }).click();
  await expect(page.getByRole("status")).toHaveText("Sleep data is unavailable.");
  await expect(page.locator("body")).not.toContainText("private-fixture-export.xml");
});
