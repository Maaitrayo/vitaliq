import { defineConfig, devices } from "@playwright/test";

const dashboard = "http://127.0.0.1:3106";
const readinessFixture = "http://127.0.0.1:8106";

export default defineConfig({
  testDir: "./tests/ui",
  use: { baseURL: dashboard },
  webServer: [
    { command: "node tests/ui/readiness-fixture.mjs", url: `${readinessFixture}/health` },
    {
      command: "npm run start -- --port 3106",
      port: 3106,
      env: { VITALIQ_API_PORT: new URL(readinessFixture).port },
    },
  ],
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "iPhone", testMatch: ["**/shell.spec.ts", "**/heart.spec.ts", "**/sleep.spec.ts", "**/activity.spec.ts"], use: { ...devices["iPhone 13"] } },
    { name: "iPad", testMatch: ["**/shell.spec.ts", "**/heart.spec.ts", "**/sleep.spec.ts", "**/activity.spec.ts"], use: { ...devices["iPad (gen 7)"] } },
  ],
});
