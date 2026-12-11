import { expect, test } from "@playwright/test";
import fixture from "../../../../tests/fixtures/activity.json";

test("matches daily activity across views and shows period totals with coverage", async ({ page }) => {
  await page.goto(`/?date=${fixture.date}`);
  const overview = page.locator('[data-slot="card"]').filter({ hasText: "Activity summary" });
  await expect(overview).toContainText(fixture.steps);
  await overview.getByRole("link", { name: "View activity and workouts" }).click();
  await expect(page.getByRole("heading", { name: "Activity", level: 1 })).toBeVisible();

  const card = (heading: string) => page.locator('[data-slot="card"]').filter({ hasText: heading });
  await expect(card("Daily activity")).toContainText(fixture.steps);
  await expect(card("Daily activity")).toContainText("Differs from interval total");
  await expect(card("Week to date")).toContainText(fixture.weekly_steps);
  await expect(card("Week to date")).toContainText("3 of 3 days observed");
  await expect(card("Month to date")).toContainText(fixture.monthly_steps);
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
});

test("opens workout details, pages history, and filters sessions by iPhone", async ({ page }) => {
  await page.goto(`/activity?date=${fixture.date}`);
  const workoutHistory = page.locator('[data-slot="card"]').filter({ hasText: "Workout history" });
  const running = workoutHistory.locator("details").filter({ hasText: "Running" });
  await running.locator("summary").click();
  await expect(running).toContainText("30 min");
  await expect(running).toContainText("40 min");
  await expect(running.getByText("Recorded 7", { exact: false })).toHaveCount(1);
  await expect(running).toContainText("Estimated 5");
  await expect(running).toContainText("3.5 km");
  await workoutHistory.getByRole("link", { name: "Older workouts" }).click();
  await expect(workoutHistory.getByRole("link", { name: "Newest workouts" })).toBeVisible();
  await expect(workoutHistory.locator("details")).toHaveCount(1);
  await page.getByLabel("Workout device").selectOption("iphone");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(workoutHistory.locator("details")).toHaveCount(1);
  const walking = workoutHistory.locator("details").filter({ hasText: "Walking" });
  await walking.locator("summary").click();
  await expect(walking).toContainText("iPhone");
  await expect(walking).toContainText("No recorded statistics.");
  await expect(walking.getByText("Unavailable", { exact: true })).toHaveCount(2);
  await expect(page.locator('[data-slot="card"]').filter({ hasText: "Daily activity" })).toContainText(fixture.steps);
});
