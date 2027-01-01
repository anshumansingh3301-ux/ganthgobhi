import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  workers: 1,
  timeout: 180000,
  expect: { timeout: 35000 },
  use: {
    actionTimeout: 16000,
    baseURL: "http://127.0.0.1:5188",
    channel: "chrome",
    viewport: { width: 1440, height: 900 },
    reducedMotion: "reduce",
    screenshot: "only-on-failure",
  },
});
