import { test, expect, Page } from "@playwright/test";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const out = "../reports/phase_9_screens/";
mkdirSync(out, { recursive: true });
async function open(p: Page) {
  await p.goto("/login");
  await p.getByText("Explore demo").click();
  await p.waitForURL("**/home");
  await p.locator('a[href="/creator"]').first().click();
  await expect(p.getByText("Start a creator workspace")).toBeVisible();
}
async function shot(p: Page, name: string) {
  await p.waitForTimeout(500);
  expect(
    await p.evaluate(() => document.documentElement.scrollWidth - innerWidth),
  ).toBeLessThanOrEqual(1);
  await p.screenshot({ path: out + name + ".png", animations: "disabled" });
}
test("Creator overview, dates, retention, topics, planner, experiment and reports", async ({
  page: p,
}) => {
  await open(p);
  await p.getByText("Load four demo channels").click();
  await expect(p.locator(".csChart svg").first()).toBeVisible();
  await shot(p, "overview");
  const tab = async (name: string) => {
    await p.locator(".csTabs").getByText(name, { exact: true }).click();
  };
  await tab("YouTube");
  await p.getByLabel("Reporting period").selectOption("28");
  await expect(p.locator(".csKpis")).toBeVisible();
  await shot(p, "youtube");
  await tab("Shorts");
  await expect(p.locator(".csChart")).toBeVisible();
  await shot(p, "shorts");
  await tab("Performance");
  await p.getByText("Thumbnail comparison").scrollIntoViewIfNeeded();
  await shot(p, "performance");
  await tab("Retention");
  await expect(p.getByText(/First point/)).toBeVisible();
  await shot(p, "retention");
  await tab("Topics");
  await p.getByText("Cluster titles").click();
  await expect(p.getByText("Save to planner").first()).toBeVisible({
    timeout: 90000,
  });
  await shot(p, "topics");
  writeFileSync(
    out + "topics.txt",
    await p.locator(".csCards article").first().innerText(),
  );
  await p.getByText("Save to planner").first().click();
  await expect(p.getByText("Saved to planner")).toBeVisible();
  await tab("Experiments");
  await p.getByLabel("Hypothesis").fill("Compare two opening hooks");
  await p.getByLabel("Primary metric").fill("APV");
  await p.getByText("Save experiment").click();
  await expect(
    p.getByRole("heading", { name: "Compare two opening hooks" }),
  ).toBeVisible();
  await shot(p, "experiments");
  await tab("Planner");
  await p.getByLabel("Title", { exact: true }).fill("Game walkthrough");
  await p.getByText("Save idea").click();
  await expect(
    p.getByRole("heading", { name: "Game walkthrough" }),
  ).toBeVisible();
  await p.getByText("Kanban").click();
  await shot(p, "planner");
  await tab("Reports");
  async function pdf(name: string) {
    const pending = p.waitForEvent("download", { timeout: 12000 });
    await p.getByText("PDF", { exact: true }).first().click();
    const f = await pending;
    await f.saveAs(out + name + ".pdf");
    expect(readFileSync(out + name + ".pdf").toString("ascii", 0, 4)).toBe(
      "%PDF",
    );
  }
  await pdf("gaming");
  await shot(p, "reports");
  await tab("Instagram");
  await expect(p.locator(".csChart")).toBeVisible();
  await shot(p, "instagram");
  await p
    .getByLabel("Channel", { exact: true })
    .selectOption({ label: "Instagram Reels Account" });
  await expect(p.locator(".csChart")).toBeVisible();
  await p.setViewportSize({ width: 390, height: 844 });
  await shot(p, "mobile-instagram");
  await tab("YouTube");
  await expect(p.locator(".csChart")).toBeVisible();
  await shot(p, "mobile-youtube");
  await tab("Instagram");
  await expect(p.locator(".csChart")).toBeVisible();
  await tab("Reports");
  await pdf("reels");
  await shot(p, "mobile-reports");
});
for (const platform of ["YouTube", "Instagram"])
  test(
    platform + " CSV preview, mapping, analytics and rollback",
    async ({ page: p }) => {
      await open(p);
      await p.getByLabel("Channel name").fill("Synthetic " + platform);
      await p
        .getByRole("combobox", { name: "Platform" })
        .selectOption(platform);
      await p.getByText("Create profile").click();
      await expect(
        p.getByText("No performance rows for this selection"),
      ).toBeVisible();
      await p.locator(".csTabs").getByText("Import").click();
      await p.locator(".csDrop input").setInputFiles({
        name: "Sample.csv",
        mimeType: "text/csv",
        buffer: Buffer.from(
          readFileSync("public/" + platform + ".csv", "utf8").replace(
            "Views,",
            "Dekhna,",
          ),
        ),
      });
      await p.getByLabel("Map Dekhna").selectOption("views");
      await expect(p.getByLabel("Map Dekhna")).toHaveValue("views");
      await p.getByText("Preview · 2 rows").scrollIntoViewIfNeeded();
      await shot(p, platform + "-preview");
      await p.getByText("Confirm import").click();
      await expect(p.getByText("2 rows imported")).toBeVisible();
      await p.locator(".csTabs").getByText("Overview").click();
      await expect(
        p
          .locator(".csKpis")
          .getByText(platform === "YouTube" ? "480" : "450", { exact: true }),
      ).toBeVisible();
      await shot(p, platform + "-imported");
      await p.locator(".csTabs").getByText("Import").click();
      p.once("dialog", (x) => x.accept());
      await p.getByRole("button", { name: "Roll back" }).click();
      await expect(p.getByRole("button", { name: "Roll back" })).toHaveCount(0);
    },
  );
