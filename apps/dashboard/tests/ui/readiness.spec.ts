import { expect, test } from "@playwright/test";

test("streams readiness and refreshes past upstream failure without shared caching", async ({ page, request, baseURL }) => {
  const fixture = "http://127.0.0.1:8106";
  await request.post(`${fixture}/hold`);
  const otherOrigins: string[] = [];
  page.on("request", (outgoing) => {
    const origin = new URL(outgoing.url()).origin;
    if (origin !== baseURL) otherOrigins.push(origin);
  });

  try {
    await page.goto("/");
    await page.getByRole("link", { name: "Check service status" }).click();
    const status = page.getByRole("status");
    await expect(status).toContainText("Checking service status…", { timeout: 4000 });
    await request.post(`${fixture}/unavailable`);
    await expect(status).toContainText("Unavailable");

    await request.post(`${fixture}/ready`);
    await page.getByRole("button", { name: "Check again" }).click();
    await expect(status).toContainText("Ready");
    const response = await request.get("/data-management");
    expect(response.headers()["cache-control"]).toContain("no-store");
    expect(response.headers()["cache-control"]).toContain("private");
    expect(otherOrigins).toEqual([]);
  } finally {
    await request.post(`${fixture}/ready`);
  }
});
