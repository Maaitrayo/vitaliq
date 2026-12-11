import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { localDay, selectLocalDay } from "../../lib/local-day";

async function useScenario(request: APIRequestContext, scenario: string) {
  const response = await request.post(`http://127.0.0.1:8106/scenario/${scenario}`);
  expect(response.status()).toBe(204);
}

function unobservedCoverage(page: Page) {
  return page.locator('[data-slot="card"]').filter({ has: page.getByLabel("Coverage date") })
    .getByText("No observations", { exact: true });
}

test.afterEach(async ({ request }) => {
  await useScenario(request, "empty");
});

test("processing keeps the previous publication available until refresh shows the new one", async ({ page, request }) => {
  await useScenario(request, "processing");
  await page.goto("/");
  const previous = page.getByRole("link", { name: "View last successful report" });
  await expect(page.getByText("Processing", { exact: true })).toBeVisible();
  await expect(page.getByText("Stale")).toBeVisible();
  await expect(previous).toHaveAttribute("href", "/data-management/imports/2");
  await expect(page.getByText("5 samples", { exact: true })).toBeVisible();
  await expect(page.getByText("1 sample", { exact: true })).toBeVisible();
  await expect(unobservedCoverage(page)).toHaveCount(1);

  await previous.click();
  await expect(page.getByRole("heading", { name: "Import report" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Promotion results" })).toBeVisible();
  await expect(page.getByText("unsupported type", { exact: true })).toBeVisible();
  await expect(page.getByText("private-fixture-export.xml")).toHaveCount(0);
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await expect(nav.getByRole("link", { name: "Data management" })).toHaveAttribute("aria-current", "location");
  await nav.getByRole("link", { name: "Overview" }).click();

  await useScenario(request, "staged");
  const refresh = page.getByRole("button", { name: "Refresh overview" });
  await refresh.click();
  await expect(page.getByText("Staged · awaiting publication", { exact: true })).toBeVisible();
  await expect(previous).toHaveAttribute("href", "/data-management/imports/2");

  await useScenario(request, "successful");
  await refresh.click();
  await expect(page.getByText("Published", { exact: true })).toBeVisible();
  await expect(previous).toHaveAttribute("href", "/data-management/imports/3");
  await expect(page.getByText("8 samples", { exact: true })).toBeVisible();
  await expect(unobservedCoverage(page)).toHaveCount(0);
  await expect(page.getByText("Stale")).toHaveCount(0);
});

test("failed attempt stays distinct from the last successful report on a narrow screen", async ({ page, request }) => {
  await useScenario(request, "failed");
  await page.setViewportSize({ width: 390, height: 664 });
  await page.goto("/");
  await expect(page.getByText("Failed", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "View last successful report" })).toHaveAttribute("href", "/data-management/imports/2");
  const hasHorizontalOverflow = () => page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(await hasHorizontalOverflow()).toBe(false);

  await page.getByRole("link", { name: "View latest attempt report" }).click();
  await expect(page.getByText("Promotion failed.", { exact: true })).toBeVisible();
  expect(await hasHorizontalOverflow()).toBe(false);
});

test("history uses the API cursor and distinguishes invalid pages and missing reports", async ({ page, request }) => {
  await useScenario(request, "successful");
  await page.goto("/data-management");
  await expect(page.getByRole("link", { name: "View report for run #3" })).toBeVisible();
  await page.getByRole("link", { name: "Older runs" }).click();
  await expect(page).toHaveURL(/before_id=2$/);
  await expect(page.getByRole("link", { name: "View report for run #1" })).toBeVisible();
  await expect(page.getByRole("link", { name: "View report for run #3" })).toHaveCount(0);
  await page.getByRole("button", { name: "Check again" }).click();
  await expect(page).toHaveURL(/before_id=2$/);
  await page.getByRole("link", { name: "Newest runs" }).click();
  await expect(page.getByRole("link", { name: "View report for run #3" })).toBeVisible();

  await page.goto("/data-management?before_id=0");
  await expect(page.getByText("This history page is invalid.")).toBeVisible();
  await page.goto("/data-management/imports/999");
  await expect(page.getByText("Import report not found.")).toBeVisible();
});

test("empty data, invalid coverage, and unavailable APIs have distinct states", async ({ page, request, baseURL }) => {
  const otherOrigins: string[] = [];
  page.on("request", (outgoing) => {
    const origin = new URL(outgoing.url()).origin;
    if (origin !== baseURL) otherOrigins.push(origin);
  });

  await useScenario(request, "empty");
  await page.goto("/");
  await expect(page.getByText("No import attempts yet.")).toBeVisible();
  await expect(page.getByText("No successful imports yet.")).toBeVisible();
  await expect(unobservedCoverage(page)).toHaveCount(3);
  await page.getByRole("link", { name: "Check service status" }).click();
  await expect(page.getByText("No import runs on this page.")).toBeVisible();

  await useScenario(request, "coverage-error");
  await page.goto("/");
  await expect(page.getByText("Coverage is unavailable.")).toBeVisible();
  await expect(page.getByRole("link", { name: "View last successful report" })).toBeVisible();

  await useScenario(request, "unavailable");
  await page.getByRole("button", { name: "Refresh overview" }).click();
  await expect(page.getByText("Import status is unavailable.")).toBeVisible();
  await page.goto("/data-management/imports/3");
  await expect(page.getByText("Import report is unavailable.")).toBeVisible();
  await expect(page.getByText("private-fixture-export.xml")).toHaveCount(0);
  expect(otherOrigins).toEqual([]);

  for (const route of ["/", "/data-management", "/data-management/imports/3"]) {
    const response = await request.get(route);
    expect(response.headers()["cache-control"]).toContain("private");
    expect(response.headers()["cache-control"]).toContain("no-store");
  }
});

test("coverage defaults to today and keeps a historical date across refresh", async ({ page, request }) => {
  await useScenario(request, "historical");
  const now = new Date();
  const today = localDay(now).date;
  const yesterday = localDay(new Date(now.getTime() - 86400000)).date;
  await page.goto("/");
  const picker = page.getByLabel("Coverage date");
  await expect(picker).toHaveValue(today);
  await expect(picker).toHaveAttribute("max", today);
  await expect(unobservedCoverage(page)).toHaveCount(3);

  await picker.fill(yesterday);
  await page.getByRole("button", { name: "View date" }).click();
  await expect(page).toHaveURL(new RegExp(`date=${yesterday}$`));
  await expect(page.getByRole("heading", { name: /^Coverage for / })).toBeVisible();
  await expect(page.getByText("5 samples", { exact: true })).toBeVisible();
  await expect(page.getByText("Stale", { exact: false })).toBeVisible();
  await expect(page.getByRole("link", { name: "View last successful report" })).toHaveAttribute("href", "/data-management/imports/2");

  await page.getByRole("button", { name: "Refresh overview" }).click();
  await expect(picker).toHaveValue(yesterday);
  await expect(page.getByText("5 samples", { exact: true })).toBeVisible();
  await page.reload();
  await expect(picker).toHaveValue(yesterday);

  await page.goto("/?date=2024-02-30");
  await expect(page.getByText("Showing today’s coverage.", { exact: false })).toBeVisible();
  await expect(picker).toHaveValue(today);
});

test("local-day windows roll across years and reject invalid calendar dates", () => {
  const today = localDay(new Date("2026-12-31T18:00:00Z"));
  expect(today.date).toBe("2026-12-31");
  expect(today.nextDate).toBe("2027-01-01");
  expect(localDay(new Date("2026-12-31T18:30:00Z")).date).toBe("2027-01-01");
  expect(selectLocalDay("2024-02-29", today)).toEqual({ date: "2024-02-29", nextDate: "2024-03-01", timeZone: today.timeZone });
  for (const invalid of ["2024-02-30", "2027-01-01", "0000-01-01", ["2024-02-29"]]) {
    expect(selectLocalDay(invalid, today)).toBeNull();
  }
});
