import { expect, test } from "@playwright/test";

test("fits the viewport and keeps navigation labeled and reachable", async ({ page, browserName, isMobile }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Overview", level: 1 })).toBeVisible();
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await expect(nav.getByRole("link", { name: "Overview" })).toHaveAttribute("aria-current", "page");
  const dataLink = nav.getByRole("link", { name: "Data management" });

  for (const link of [...await nav.getByRole("link").all(), page.getByRole("link", { name: "Check service status" })]) {
    const rect = await link.boundingBox();
    expect(rect?.width).toBeGreaterThanOrEqual(44);
    expect(rect?.height).toBeGreaterThanOrEqual(44);
  }
  const hasHorizontalOverflow = () => page.evaluate(() => {
    return document.documentElement.scrollWidth > window.innerWidth;
  });
  expect(await hasHorizontalOverflow()).toBe(false);

  const skipLink = page.getByRole("link", { name: "Skip to content" });
  // The Windows WebKit runner skips links during Tab navigation.
  if (browserName === "webkit") {
    await skipLink.focus();
  } else {
    await page.keyboard.press("Tab");
  }
  await expect(skipLink).toBeFocused();
  await expect(skipLink).toBeInViewport();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();

  await page.goto("/");
  if (browserName === "webkit") {
    await dataLink.focus();
  } else {
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab");
  }
  await expect(dataLink).toBeFocused();
  await expect(dataLink).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Data management", level: 1 })).toBeVisible();
  await expect(dataLink).toHaveAttribute("aria-current", "page");
  expect(await hasHorizontalOverflow()).toBe(false);

  if (isMobile) {
    await nav.getByRole("link", { name: "Overview" }).tap();
    await expect(page.getByRole("heading", { name: "Overview", level: 1 })).toBeVisible();
  }
});

test("text and focus colors meet contrast thresholds", async ({ page }) => {
  await page.goto("/");
  const pairs = await page.evaluate(() => {
    const style = (selector: string) => getComputedStyle(document.querySelector(selector)!);
    const luminance = (color: string) => {
      const rgb = color.match(/[\d.]+/g)!.map((value) => Number(value) / 255);
      const linear = rgb.map((value) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
      return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
    };
    const ratio = (foreground: string, background: string) => {
      const levels = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
      return (levels[0] + 0.05) / (levels[1] + 0.05);
    };
    const canvas = style("body").backgroundColor;
    const sidebar = style(".shell-header").backgroundColor;
    const card = style('[data-slot="card"]').backgroundColor;
    const active = style('[aria-current="page"]');
    return [
      { label: "body text", actual: ratio(style(".page-heading p").color, canvas), minimum: 4.5 },
      { label: "card text", actual: ratio(style('[data-slot="card-description"]').color, card), minimum: 4.5 },
      { label: "inactive navigation", actual: ratio(style('nav a[href="/data-management"]').color, sidebar), minimum: 4.5 },
      { label: "active navigation", actual: ratio(active.color, active.backgroundColor), minimum: 4.5 },
      { label: "action", actual: ratio(style(".action").color, style(".action").backgroundColor), minimum: 4.5 },
      { label: "navigation focus", actual: ratio(style(".brand-mark").color, sidebar), minimum: 3 },
    ];
  });

  for (const { label, actual, minimum } of pairs) {
    expect(actual, label).toBeGreaterThanOrEqual(minimum);
  }
});
