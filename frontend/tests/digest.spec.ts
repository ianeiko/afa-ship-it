import { expect, test, type Page } from "@playwright/test";

const SHOTS = "../.verify/playwright";

// Open the page, then switch to an issue that isn't the one it opened on.
async function openAnotherIssue(page: Page) {
  if (!process.env.PAGE_URL) throw new Error("Set PAGE_URL (scripts/servers.sh up prints it).");
  await page.goto("/");
  const days = page.getByRole("navigation", { name: "Issues" }).getByRole("button");
  await expect(days).toHaveCount(5);
  await expect(days.first()).toHaveAttribute("aria-pressed", "true");
  const other = days.nth(2);
  await other.click();
  await expect(other).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("status")).toHaveCount(0);
  return { days, bullets: page.locator(".digest li") };
}

test("another issue shows five day buttons and links with an href", async ({ page }) => {
  const { days } = await openAnotherIssue(page);
  await expect(days).toHaveCount(5);
  const links = page.locator(".digest a");
  expect(await links.count()).toBeGreaterThan(0);
  for (const href of await links.evaluateAll((as) => as.map((a) => a.getAttribute("href"))))
    expect(href, "every link has an href").toMatch(/^https?:\/\//);
  await page.screenshot({ path: `${SHOTS}/digest.png`, fullPage: true });
});

test("another issue shows 5 to 8 bullets", async ({ page }) => {
  const { bullets } = await openAnotherIssue(page);
  await expect(bullets.first()).toBeVisible();
  const n = await bullets.count();
  expect(n, "bullets").toBeGreaterThanOrEqual(5);
  expect(n, "bullets").toBeLessThanOrEqual(8);
});

test("each bullet has a visible disc marker", async ({ page }) => {
  const { bullets } = await openAnotherIssue(page);
  await expect(bullets.first()).toBeVisible();
  const markers = await bullets.evaluateAll((lis) =>
    lis.map((li) => {
      const s = getComputedStyle(li);
      const room = parseFloat(getComputedStyle(li.parentElement!).paddingLeft);
      // An outside marker sits in the list's left padding; with none it is cut off.
      const visible = s.listStylePosition === "inside" || room >= 8;
      return `${s.display} ${s.listStyleType} ${visible ? "visible" : "clipped"}`;
    }),
  );
  for (const marker of markers) expect(marker, "the bullet's marker").toBe("list-item disc visible");
});
