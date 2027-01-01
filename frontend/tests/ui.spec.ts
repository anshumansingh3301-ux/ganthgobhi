import { test, expect, Page } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { mkdirSync } from "node:fs";
const shots = "../reports/phase_8_screens/";
mkdirSync(shots, { recursive: true });
const email = randomUUID() + "@example.com",
  pass = randomUUID();
async function shot(p: Page, name: string) {
  await p.waitForTimeout(400);
  await p.evaluate(async () => {
    await document.fonts.ready;
  });
  expect(
    await p.evaluate(() => document.documentElement.scrollWidth - innerWidth),
    name,
  ).toBeLessThanOrEqual(1);
  await p.screenshot({ path: shots + name + ".png", animations: "disabled" });
}
async function goto(p: Page, path: string) {
  await p.goto("/" + path);
  await p.locator("main").waitFor({ timeout: 18000 });
  await p.waitForTimeout(300);
}
async function register(p: Page) {
  await p.goto("/register");
  await p.getByPlaceholder("Your name").fill("Demo Viewer");
  await p.getByPlaceholder("you@example.com").fill(email);
  await p.getByPlaceholder("At least 12 characters").fill(pass);
  await p.getByRole("button", { name: "Create account" }).click();
  await expect(p.locator(".catGrid button")).toHaveCount(10);
}
async function login(p: Page) {
  await p.goto("/login");
  await p.getByPlaceholder("you@example.com").fill(email);
  await p.getByPlaceholder("At least 12 characters").fill(pass);
  await p.getByRole("button", { name: "Sign in" }).click();
  await expect(p).toHaveURL(/home/);
}
const errors: string[] = [];
test.beforeEach(async ({ page }) => {
  errors.length = 0;
  page.on("response", (r) => {
    if (r.url().includes("/api/v1/") && r.status() >= 400)
      console.log("http", r.status(), r.url().split("?")[0]);
  });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (msg) => {
    if (
      msg.type() === "error" &&
      !msg.text().includes("Failed to load resource")
    )
      errors.push(msg.text().slice(0, 200));
  });
});
test.afterEach(() => expect(errors).toEqual([]));
test.describe.configure({ mode: "serial" });
test("registration, onboarding, live ranking, explanation and feedback", async ({
  page: p,
}) => {
  await p.goto("/login");
  await p.locator(".mosaic").waitFor();
  await shot(p, "login");
  await p.goto("/register");
  await p.getByPlaceholder("Your name").waitFor();
  await shot(p, "register");
  await register(p);
  for (const name of [
    "Gaming",
    "Technology",
    "Travel",
    "Science",
    "Entertainment",
  ])
    await p.getByRole("button", { name, exact: true }).click();
  await shot(p, "onboarding");
  await p.getByRole("button", { name: "Continue" }).click();
  await p.locator("article").first().waitFor({ timeout: 75000 });
  await shot(p, "home");
  await p.locator(".why").first().click();
  await p.locator("dialog").waitFor();
  await shot(p, "explanation");
  await p.keyboard.press("Escape");
  await p.locator(".more").first().click();
  await p.getByRole("button", { name: "Like", exact: true }).click();
  await expect(p.getByRole("status")).toHaveText("Liked");
  await p.locator(".more").nth(1).click();
  await p.getByRole("button", { name: "Dislike", exact: true }).click();
  await expect(p.getByRole("status")).toHaveText("Disliked");
  await p.locator("article a").first().click();
  await p.getByText("Simulate completion").click();
  await expect(p.getByRole("status")).toContainText("watch recorded");
  await shot(p, "simulator");
  await p.locator(".identity").click();
  await p.getByText("Sign out").click();
  await expect(p).toHaveURL(/login/);
});
test("login, search comparison, history and algorithm lab", async ({
  page: p,
}) => {
  await login(p);
  await p.locator("article").first().waitFor();
  await p.locator("#search").fill("gaming");
  await p.locator("#search").press("Enter");
  await p.getByText("Compare", { exact: true }).click();
  await expect(p.locator(".split .card").first()).toBeVisible({
    timeout: 90000,
  });
  await expect(p.locator(".split .grid8")).toHaveCount(2, { timeout: 90000 });
  await shot(p, "search");
  await goto(p, "playground");
  await p.locator(".rankItem").first().waitFor({ timeout: 18000 });
  await p.getByRole("slider", { name: "Semantic", exact: true }).fill("75");
  await p.getByText("Run comparison").click();
  await p.getByText("Run comparison").waitFor();
  await p.getByText("Save preset").click();
  await expect(p.getByText("Preset saved")).toBeVisible();
  await p.evaluate(() => scrollTo(0, 0));
  await p.waitForTimeout(3800);
  await shot(p, "playground");
  await goto(p, "history");
  await p.getByText("Simulated", { exact: true }).click();
  await p.locator("article").first().waitFor();
  await shot(p, "history");
  await goto(p, "experiments");
  await p.getByText("Run experiment").click();
  await p.getByText("Interest adaptation").waitFor({ timeout: 90000 });
  await shot(p, "experiments");
  await p.getByLabel("Scenario").selectOption("Model comparison");
  await p.getByText("Run experiment").click();
  await p.locator("table").waitFor();
  await shot(p, "benchmarks");
});
test("private MP4 import, playback, shorts and real analytics", async ({
  page: p,
}) => {
  await login(p);
  await p.locator("header .import").click();
  await p
    .locator("input[type=file]")
    .setInputFiles(process.env.RM_SAMPLE || "../.local/qa8/original.mp4");
  await p.locator("input[name=title]").fill("Motion study · Test pattern");
  await p.locator("dialog button.primary").click();
  await p.locator("article").first().waitFor({ timeout: 35000 });
  await shot(p, "library");
  await p.locator("article a").first().click();
  await p.getByRole("button", { name: "Play", exact: true }).click();
  await p.waitForFunction(
    () => document.querySelector("video")!.currentTime > 1,
  );
  await shot(p, "player");
  await p.getByRole("button", { name: "Pause", exact: true }).click();
  await goto(p, "shorts");
  await p.locator("video").first().waitFor();
  await shot(p, "shorts");
  await goto(p, "analytics");
  await p.locator(".chart").first().waitFor();
  await shot(p, "playback-analytics");
  await p.getByText("Simulator", { exact: true }).click();
  await p.locator(".chart").first().waitFor();
  await shot(p, "analytics");
  await goto(p,"search?q=motion");
  await p.getByRole("button",{name:"Local",exact:true}).click();
  await expect(p.locator("article").first()).toBeVisible({timeout:60000});
  await p.getByRole("button",{name:"Keyword",exact:true}).click();
  await expect(p.locator("article").first()).toBeVisible();
});
test("desktop routes, viewport checks and mobile navigation", async ({
  page: p,
}) => {
  await login(p);
  for (const url of [
    "trending",
    "discover",
    "profile",
    "settings",
    "channel/C010",
  ]) {
    await goto(p, url);
    await shot(p, url.split("/")[0]);
  }
  await goto(p, "home");
  await p.locator("article").first().waitFor();
  for (const [width, height] of [
    [1920, 1080],
    [1366, 768],
    [768, 1024],
    [390, 844],
    [360, 800],
  ]) {
    await p.setViewportSize({ width, height });
    await shot(p, "home-" + width);
  }
  await p.locator('nav a[href="/playground"]').click();
  await p.locator(".rankItem").first().waitFor({ timeout: 18000 });
  await shot(p, "mobile-playground");
  for (const url of [
    "analytics",
    "library",
    "settings",
    "shorts",
    "experiments",
  ]) {
    await goto(p, url);
    await shot(p, "mobile-" + url);
  }
  await p.goto("/admin");
  await expect(p).toHaveURL(/home/);
  await p.goto("/missing-route");
  await p.getByText(/404/).waitFor();
  await shot(p, "not-found");
});
test("temporary demo and server failure recovery", async ({ page: p }) => {
  await p.goto("/login");
  await p.route("**/api/v1/recommendations/feed*", (route) =>
    route.fulfill({
      status: 503,
      json: { error: { message: "Temporary outage" } },
    }),
  );
  await p.getByText("Explore demo").click();
  await p.getByText("Retry").click();
  await p.unroute("**/api/v1/recommendations/feed*");
  await p.getByText("Retry").click();
  await p.locator("article").first().waitFor();
  await goto(p, "library");
  await expect(p.locator("article")).toHaveCount(0);
  await p.locator(".identity").click();
  await p.getByText("Sign out").click();
  await expect(p).toHaveURL(/login/);
});
test("session expiry returns to login and light mode works",async({page:p})=>{
 await login(p)
 await p.getByRole('button',{name:"Toggle theme"}).click()
 await expect(p.locator('html')).toHaveAttribute('data-theme','light')
 await p.locator('article').first().waitFor()
 await shot(p,"light-home")
 await p.context().clearCookies()
 await p.reload()
 await expect(p).toHaveURL(/login/)
})
test("administrator aggregates and status",async({page:p})=>{
 test.skip(!process.env.RM_QA_ADMIN,"requires isolated administrator fixture")
 await p.goto('/login')
 await p.getByPlaceholder("you@example.com").fill(process.env.RM_QA_ADMIN!)
 await p.getByPlaceholder("At least 12 characters").fill(process.env.RM_QA_PASS!)
 await p.getByRole('button',{name:'Sign in'}).click()
 await expect(p).toHaveURL(/home/)
 await p.locator('aside a[href="/admin"]').click()
 await p.getByText("Check API").click()
 await p.getByText(/ready · sqlite/).waitFor()
 await shot(p,'admin')
})
