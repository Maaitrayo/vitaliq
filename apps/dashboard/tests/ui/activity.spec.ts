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

test("shows training volume, effort and zone coverage with gaps in the reference weeks", async ({ page }) => {
  await page.goto(`/activity?date=${fixture.date}`);
  const card = page.locator('[data-slot="card"]').filter({ has: page.getByRole("heading", { name: "Training load" }) });
  await expect(card).toContainText("Recent 7 days, 26 Nov 2026 to 2 Dec 2026");
  await expect(card).toContainText("Prior 28 days, 29 Oct 2026 to 25 Nov 2026");
  await expect(card).toContainText("Workout volume");
  await expect(card).toContainText("90 min");
  await expect(card).toContainText("210 score × min");
  await expect(card).toContainText("150 score × min");
  await expect(card).toContainText("15 of 90 workout min with zone data");
  await expect(card).toContainText("1 of 4 weeks with evidence");
  await expect(card).toContainText("Insufficient history");

  await page.getByLabel("Workout device").selectOption("iphone");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(card).toContainText("0 of 1 workouts");
  await expect(card).toContainText("No usable recorded heart-rate zone exposure.");
  await expect(card).not.toContainText("210 score × min");
});

test("shows imported goal rings and accessible trend values, including gaps and filtered workouts", async ({ page }) => {
  await page.goto(`/activity?date=${fixture.date}`);
  const rings = page.locator('[data-slot="card"]').filter({ hasText: "Activity rings" });
  await expect(rings.locator('[data-ring="move"]')).toContainText("550 / 500 kcal");
  await expect(rings.locator('[data-ring="move"]')).toContainText("110%");
  await expect(rings.locator('[data-ring="exercise"]')).toContainText("6 / 30 min");
  await expect(rings.locator('[data-ring="stand"]')).toContainText("8 / 12 h");

  const metric = page.getByLabel("Trend metric");
  const chart = page.locator(".activity-trend-chart svg").first();
  await expect(chart).toBeVisible();
  await metric.selectOption("exercise_minutes");
  await page.getByText("Daily trend values", { exact: true }).click();
  const table = page.getByRole("table");
  await expect(table.getByRole("cell", { name: "No observations" })).toBeVisible();
  await expect(table.getByRole("cell", { name: "4 min" })).toBeVisible();

  await page.getByLabel("Workout device").selectOption("iphone");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page).toHaveURL(/source=iphone/);
  await expect(chart).toBeVisible();
  await metric.selectOption("workout_count");
  if (!await table.isVisible()) await page.getByText("Daily trend values", { exact: true }).click();
  await expect(table.getByRole("cell", { name: "0", exact: true })).toBeVisible();
  await expect(table.getByRole("cell", { name: "1", exact: true })).toBeVisible();
  await expect(rings.locator('[data-ring="move"]')).toContainText("550 / 500 kcal");
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);

  await page.goto("/activity?date=2026-12-03");
  await expect(rings.getByText("Goal unavailable", { exact: true })).toHaveCount(3);
});

test.describe("Activity in a browser using German locale", () => {
  test.use({ locale: "de-DE" });

  test("keeps the server-rendered dates after hydration", async ({ page }) => {
    const hydrationErrors: string[] = [];
    const captureHydrationError = (message: string) => {
      if (/hydration|Minified React error #(?:418|423|425)\b/i.test(message)) hydrationErrors.push(message);
    };
    page.on("pageerror", (error) => captureHydrationError(error.message));
    page.on("console", (message) => {
      if (message.type() === "error") captureHydrationError(message.text());
    });

    const response = await page.goto(`/activity?date=${fixture.date}`);
    expect(await response?.text()).toContain('<time dateTime="2026-12-01">1 Dec 2026</time>');
    await expect(page.locator(".activity-trend-chart svg").first()).toBeVisible();
    await page.getByLabel("Trend metric").selectOption("exercise_minutes");
    await page.getByText("Daily trend values", { exact: true }).click();
    const table = page.getByRole("table");
    await expect(table.locator('time[datetime="2026-12-01"]')).toHaveText("1 Dec 2026");
    await expect(table.getByRole("cell", { name: "4 min", exact: true })).toBeVisible();
    expect(hydrationErrors).toEqual([]);
  });
});
