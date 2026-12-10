import { expect, test } from "@playwright/test";
import heart from "../../../../tests/fixtures/heart.json";
import { formatCalendarDate, shiftCalendarDate } from "../../lib/local-day";

test("Heart and Overview agree on the selected date, source and reference", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (req) => requests.push(req.url()));
  await page.goto(`/?date=${heart.date}`);
  const cardiovascular = page.locator('[data-slot="card"]').filter({
    has: page.getByRole("heading", { name: "Cardiovascular" }),
  });
  await expect(cardiovascular).toContainText("Asia/Kolkata");
  const overview = cardiovascular.locator(".heart-snapshot");
  const resting = heart.expected_points.find((point) => point.metric === "RestingHeartRate" && point.source_id === 1)!;
  await expect(overview).toContainText(`${resting.value} count/min`);
  await expect(overview).toContainText(`${resting.sample_count} samples · Source 1`);
  await expect(overview).toContainText(`Baseline ${resting.baseline_median} count/min · ${resting.baseline_days} observed days`);
  const reference = [shiftCalendarDate(heart.date, -28), shiftCalendarDate(heart.date, -1)].map(formatCalendarDate);
  await expect(overview).toContainText(`Reference ${reference.join(" – ")}`);
  const snapshot = await overview.innerText();

  await page.getByRole("link", { name: "View heart trends" }).click();
  await expect(page).toHaveURL(new RegExp(`/heart\\?date=${heart.date}$`));
  await expect(page.getByRole("navigation").getByRole("link", { name: "Heart" })).toHaveAttribute("aria-current", "page");
  const selected = page.locator('[data-slot="card"]').filter({ has: page.getByRole("heading", { name: "Selected day" }) });
  await expect(selected.locator(".heart-snapshot")).toHaveText(snapshot, { useInnerText: true });
  const reportingWindow = [heart.window.start_date, heart.date].map(formatCalendarDate).join(" – ");
  await expect(page.getByText(reportingWindow, { exact: true })).toBeVisible();
  await expect(page.getByLabel("Reporting date")).toHaveValue(heart.date);

  await page.getByLabel("Metric").selectOption({ label: "VO₂ max" });
  await page.getByRole("button", { name: "View trend" }).click();
  await page.getByText("Daily values and reference periods", { exact: true }).click();
  const daily = page.locator(".heart-daily-list");
  await expect(daily).toContainText("43.5 mL/min·kg · 1 sample");
  await expect(daily).toContainText("No observations");
  await expect(daily).toContainText("Baseline unavailable · 1 of 7 required days");

  const workoutHeading = `Running · ${formatCalendarDate(heart.expected_workout.date)}`;
  const workouts = page.locator("details").filter({ has: page.locator("summary").filter({ hasText: workoutHeading }) });
  await workouts.first().locator("summary").click();
  await expect(workouts.first()).toContainText(`Running HR mean ${heart.expected_workout.running_heart_rate[0].value} count/min`);
  await expect(workouts.first()).toContainText("Recorded coverage 210 s of 600 s");
  await workouts.last().locator("summary").click();
  await expect(workouts.last()).toContainText("Running HR unavailable.");
  await expect(workouts.last()).toContainText("Zone time unavailable.");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(requests.every((url) => new URL(url).port === "3106")).toBe(true);
});

test("Heart distinguishes empty data and service failure", async ({ page }) => {
  await page.goto("/heart?date=2026-12-07");
  await expect(page.getByText("No published workouts started in this reporting window.")).toBeVisible();
  await expect(page.getByText("No observations in this reporting window.", { exact: true })).toBeVisible();

  await page.goto("/heart?date=2026-12-06");
  await expect(page.getByText("Cardiovascular data is unavailable.")).toBeVisible();
  await expect(page.getByText("private-fixture-export.xml")).toHaveCount(0);
});
