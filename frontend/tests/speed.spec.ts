import { test, expect, Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { join, dirname } from "node:path";
import { writeFileSync, mkdirSync } from "node:fs";
const speeds = [0.5, 0.75, 1, 1.25, 1.5, 2];
const output = "../reports/phase12";
async function enter(p: Page, rate: number, restart: boolean) {
  const email = process.env.RM_VIEWER!.replace("@", "-speed" + rate + "@");
  await p.goto(restart ? "/login" : "/register");
  if (!restart) await p.getByPlaceholder("Your name").fill("Playback QA");
  await p.getByPlaceholder("you@example.com").fill(email);
  await p
    .getByPlaceholder("At least 12 characters")
    .fill(process.env.RM_VIEWER_PASS!);
  await p
    .getByRole("button", {
      name: restart ? "Sign in" : "Create account",
      exact: true,
    })
    .click();
  if (!restart) await p.getByText("Skip for now").click();
  await p.waitForURL("**/home");
}
async function upload(p: Page, file: string) {
  await p.locator("header .import").click();
  await p.locator("input[type=file]").setInputFiles(file);
  await p.locator("input[name=title]").fill("Clock test");
  await p.locator("dialog button.primary").click();
  await p
    .locator(".cardTitle")
    .filter({ hasText: "Clock test" })
    .first()
    .click();
  await p.locator("video").waitFor();
  await p.waitForFunction(() => document.querySelector("video")!.duration > 0);
}
// Read from a fresh history navigation, after the old player has unmounted.
// An in-flight metrics refetch from the previous page can be cancelled by reload.
async function persisted(p: Page) {
  await p.goto("/history");
  const card = p
    .locator(".cardTitle")
    .filter({ hasText: "Clock test" })
    .first();
  await card.waitFor();
  const response = p.waitForResponse(
    (r) => r.url().endsWith("/metrics") && r.ok(),
  );
  await card.click();
  return (await response).json();
}
test("timeline coverage at six speeds and persistence", async ({
  browser,
  page,
}) => {
  test.setTimeout(350000);
  mkdirSync(output, { recursive: true });
  if (process.env.RM_RESTART === "1") {
    await enter(page, 2, true);
    await page.goto("/history");
    await page
      .locator(".cardTitle")
      .filter({ hasText: "Clock test" })
      .first()
      .click();
    await expect(page.getByTestId("coverage")).toContainText("100.00% watched");
    await expect(page.getByTestId("coverage")).toContainText("60.0 s unique");
    console.log("Persisted", await page.getByTestId("coverage").innerText());
    return;
  }
  const file = join(dirname(process.env.RM_SAMPLE!), "clock60.mp4");
  execFileSync("ffmpeg", [
    "-v",
    "error",
    "-f",
    "lavfi",
    "-i",
    "testsrc2=size=320x180:rate=15:duration=60",
    "-c:v",
    "libx264",
    "-preset",
    "ultrafast",
    "-pix_fmt",
    "yuv420p",
    "-movflags",
    "+faststart",
    file,
  ]);
  const measurements = await Promise.all(
    speeds.map(async (rate, i) => {
      const p = await browser.newPage();
      await p.waitForTimeout(i * 1300);
      const errors: number[] = [];
      p.on("response", (r) => {
        if (r.url().endsWith("/event") && !r.ok()) errors.push(r.status());
      });
      await enter(p, rate, false);
      await upload(p, file);
      await p.getByLabel("Playback speed").selectOption(String(rate));
      const elapsed = await p
        .locator("video")
        .evaluate(async (el: HTMLVideoElement) => {
          el.muted = true;
          const ended = new Promise<void>((resolve) =>
            el.addEventListener("ended", () => resolve(), { once: true }),
          );
          await el.play();
          const t = performance.now();
          await ended;
          return (performance.now() - t) / 1000;
        });
      await expect(p.getByTestId("coverage")).toContainText("100.00% watched");
      const result = await persisted(p);
      console.log("Measured", rate, elapsed, JSON.stringify(result), errors);
      expect(errors).toEqual([]);
      expect(Math.abs(elapsed - 60 / rate)).toBeLessThan(3);
      expect(Math.abs(result.elapsed_seconds - elapsed)).toBeLessThan(1.5);
      expect(result.unique_seconds).toBeCloseTo(60, 2);
      expect(result.content_seconds).toBeCloseTo(60, 2);
      expect(result.playback_speed).toBe(rate);
      await p.close();
      return { rate, wall_seconds: elapsed, ...result };
    }),
  );
  writeFileSync(output + "/speeds.json", JSON.stringify(measurements, null, 2));
  await enter(page, 3, false);
  await upload(page, file);
  const video = page.locator("video");
  await video.evaluate(async (el: HTMLVideoElement) => {
    el.muted = true;
    await el.play();
  });
  await page.waitForFunction(
    () => document.querySelector("video")!.currentTime > 2,
  );
  await page.getByLabel("Playback speed").selectOption("2");
  await page.waitForFunction(
    () => document.querySelector("video")!.currentTime > 5,
  );
  await video.evaluate((v: HTMLVideoElement) => v.pause());
  await page.waitForTimeout(800);
  async function jump(position: number) {
    await video.evaluate(async (el: HTMLVideoElement, t) => {
      const seeked = new Promise<void>((done) =>
        el.addEventListener("seeked", () => done(), { once: true }),
      );
      el.currentTime = t;
      await seeked;
      await el.play();
    }, position);
  }
  await jump(1);
  await page.waitForFunction(
    () => document.querySelector("video")!.currentTime > 4,
  );
  await jump(56);
  await page.waitForFunction(() => document.querySelector("video")!.ended);
  await expect(page.getByTestId("coverage")).toContainText("s skipped");
  await page.waitForTimeout(1000);
  // Replay from the beginning. The first second was already watched.
  await jump(0);
  await page.waitForFunction(
    () => document.querySelector("video")!.currentTime > 1,
  );
  await video.evaluate((v: HTMLVideoElement) => v.pause());
  await expect(page.getByTestId("coverage")).toContainText("1 replay");
  const partial = await persisted(page);
  expect(partial.replay_count).toBe(1);
  console.log("Seek and speed change", partial);
  expect(partial.unique_seconds).toBeGreaterThan(8);
  expect(partial.unique_seconds).toBeLessThan(11);
  expect(partial.skipped_seconds).toBeGreaterThan(49);
  expect(partial.content_seconds).toBeGreaterThan(partial.unique_seconds + 2);
  writeFileSync(output + "/mixed.json", JSON.stringify(partial, null, 2));
});
