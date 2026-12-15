import { defineConfig } from "@playwright/test";

// The page checks: PAGE_URL=<page> npm run check (scripts/servers.sh up prints it).
export default defineConfig({
  testDir: "tests",
  outputDir: "../.verify/playwright/results",
  reporter: "list",
  timeout: 60_000,
  use: { baseURL: process.env.PAGE_URL, browserName: "chromium", headless: true },
});
