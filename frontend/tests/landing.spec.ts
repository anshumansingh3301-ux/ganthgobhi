import { test, expect } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
const out = "../screenshots/";
test("release landing, demo, original video and reset", async ({ page: p }) => {
  mkdirSync(out, { recursive: true });
  await p.goto("/");
  await expect(p.getByRole("heading", { level: 1 })).toBeVisible();
  const time = await p.evaluate(() => performance.now());
  writeFileSync(out + "landing_ms.txt", String(time));
  await p.evaluate(() => document.fonts.ready);
  for (const [w, h] of [
    [1440, 900],
    [390, 844],
    [360, 800],
  ]) {
    await p.setViewportSize({ width: w, height: h });
    await expect
      .poll(() =>
        p.evaluate(() => document.documentElement.scrollWidth - innerWidth),
      )
      .toBeLessThanOrEqual(1);
    await p.screenshot({ path: out + (process.env.RC_SHOW?"showcase-":"landing-") + w + ".png" });
  }
  await p.setViewportSize({ width: 1440, height: 900 });
  await p.getByRole("button", { name: "Semantic search" }).click();
  await p.getByRole("combobox").selectOption("2");
  await p.getByRole("button", { name: "Creator Studio" }).click();
  await expect(p.locator(".tour img")).toBeVisible();
  await p.getByRole("button", { name: "Ranking lab" }).click();
  await p.getByLabel("Content weight").fill("70");
  await p.getByRole("button", { name: "Explore Demo" }).click();
  await expect(p).toHaveURL(/home/);
  await expect(p.getByText("Reset demo")).toBeVisible();
  if (process.env.RC_SHOW) {
    await expect(p.getByText(/Lite mode/)).toBeVisible();
    await p.goto("/creator");
    await expect(
      p.getByLabel("Channel", { exact: true }).locator("option"),
    ).toHaveCount(4);
    await expect(p.locator(".csChart")).toBeVisible();
    await p.goto("/playground");
    await expect(p.locator("input[type=range]").first()).toBeVisible();
  }
  expect(
    await p.evaluate(async () => {
      const v = document.createElement("video");
      v.src = "/sample.mp4";
      v.muted = true;
      await v.play();
      await new Promise((r) => setTimeout(r, 500));
      v.pause();
      return v.currentTime;
    }),
  ).toBeGreaterThan(0);
  await p.getByText("Reset demo").click();
  await expect(p).toHaveURL(process.env.RC_SHOW ? /5188\/$/ : /login/);
});
