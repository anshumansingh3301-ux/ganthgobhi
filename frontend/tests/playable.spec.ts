import { test, expect, Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { dirname, join } from "node:path";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
const out = "../reports/phase_11_screens/";
const tech = "Python systems",
  sibling = "Python hardware";
const clips = [
  ["Arcade racing", "Gaming", "Arcade"],
  ["Arcade challenge", "Gaming", "Arcade"],
  [tech, "Technology", "Lab"],
  [sibling, "Technology", "Lab"],
  ["City walks", "Travel", "Tour"],
];
async function shot(p: Page, name: string) {
  await p.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all(
      [...document.images]
        .filter((i) => i.loading !== "lazy" || i.y < innerHeight)
        .map((i) => i.decode().catch(() => {})),
    );
  });
  await p.screenshot({ path: out + name + ".png", animations: "disabled" });
}
async function account(p: Page, login = false, other = false) {
  await p.goto(login ? "/login" : "/register");
  if (!login)
    await p
      .getByPlaceholder("Your name")
      .fill(other ? "Second viewer" : "Demo viewer");
  await p
    .getByPlaceholder("you@example.com")
    .fill(other ? randomUUID() + "@example.com" : process.env.RM_VIEWER!);
  await p
    .getByPlaceholder("At least 12 characters")
    .fill(other ? randomUUID() : process.env.RM_VIEWER_PASS!);
  await p
    .getByRole("button", {
      name: login ? "Sign in" : "Create account",
      exact: true,
    })
    .click();
  if (!login) {
    await p.getByRole("button", { name: "Gaming", exact: true }).click();
    await p.getByRole("button", { name: "Continue", exact: true }).click();
  }
  await p.waitForURL("**/home");
}
async function feed(p: Page) {
  await p.goto("/home?feed=playable");
  await expect(p.locator(".cardTitle")).toHaveCount(5, { timeout: 90000 });
  return p.locator(".cardTitle").allTextContents();
}
test("private feed playback and service restart", async ({
  page: p,
  browser,
}) => {
  mkdirSync(out, { recursive: true });
  const restart = process.env.RM_RESTART === "1";
  await account(p, restart);
  if (restart) {
    const order = await feed(p);
    console.log("Restart", order);
    expect(order[0]).toBe(sibling);
    const prior = JSON.parse(readFileSync(out + "ranking.json", "utf8"));
    expect(order).toEqual(prior.after);
    writeFileSync(
      out + "ranking.json",
      JSON.stringify({ ...prior, restart: order }, null, 2),
    );
    await p.goto("/history");
    await expect(p.locator(".cardTitle").first()).toHaveText(tech);
    await shot(p, "history");
    await p.goto("/settings");

    await expect(p.getByText("Gaming", { exact: true })).toBeVisible();
    const other = await browser.newPage();
    await account(other, false, true);
    await other.goto("/home?feed=playable");
    await expect(other.getByText("No matching videos here yet.")).toBeVisible();
    await expect(other.locator("article")).toHaveCount(0);
    await shot(other, "isolated");
    await other.close();
    return;
  }
  for (const [i, [title, category, creator]] of clips.entries()) {
    const file = join(dirname(process.env.RM_SAMPLE!), "clip" + i + ".mp4");
    execFileSync("ffmpeg", [
      "-v",
      "error",
      "-f",
      "lavfi",
      "-i",
      "testsrc2=size=640x360:rate=24:duration=6,hue=h=" + i * 65,
      "-c:v",
      "libx264",
      "-pix_fmt",
      "yuv420p",
      file,
    ]);
    await p.locator("header .import").click();
    await p.locator("input[type=file]").setInputFiles(file);
    await p.locator("input[name=title]").fill(title);
    await p.locator("input[name=creator_id]").fill(creator);
    await p.locator("select[name=category]").selectOption({ label: category });
    await p.locator("dialog button.primary").click();
    await expect(p.locator("dialog")).toHaveCount(0);
    await expect(p.locator(".cardTitle")).toHaveCount(i + 1);
  }
  const before = await feed(p);
  console.log("Before", before);
  expect(before[0]).toContain("Arcade");
  await shot(p, "before");

  await p.locator(".cardTitle").filter({ hasText: tech }).click();
  await p.getByRole("button", { name: "Play", exact: true }).click();
  await p.waitForFunction(
    () => document.querySelector("video")!.currentTime > 2,
  );
  await shot(p, "watch");
  await p.waitForFunction(() => document.querySelector("video")!.ended);
  await p
    .locator(".actions")
    .getByRole("button", { name: "Like", exact: true })
    .click();
  await expect(p.getByRole("status")).toHaveText("Liked");
  await p.getByText("Refresh my feed").click();
  await expect(p).toHaveURL(/home\?feed=playable/);
  await expect(p.locator(".cardTitle")).toHaveCount(5);
  await expect(p.locator(".cardTitle").first()).toHaveText(sibling);
  const after = await p.locator(".cardTitle").allTextContents();
  console.log("After", after);
  writeFileSync(
    out + "ranking.json",
    JSON.stringify({ before, after }, null, 2),
  );
  await shot(p, "after");
  await p.locator(".why").first().click();
  await p.locator("dialog").waitFor();
  await shot(p, "why");
  await p.keyboard.press("Escape");
  await p.setViewportSize({ width: 390, height: 844 });
  await expect(p.locator("nav")).toBeVisible();
  await shot(p, "mobile");
  await p.locator('nav a[href="/home"]').click();
  await expect(p.getByLabel("Ranking model")).toBeVisible();
});
