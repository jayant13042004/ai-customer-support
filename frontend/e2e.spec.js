import { test, expect } from "@playwright/test";
for (const width of [390, 1300]) {
  test("demo " + width, async ({ page }) => {
    test.setTimeout(80000);
    await page.setViewportSize({ width, height: 840 });
    await page.goto(process.env.DEMO_URL || "http://localhost:5173");
    const track = page.getByRole("button", { name: /Track a delivery/ });
    await expect(track).toBeEnabled({ timeout: 65000 });
    expect(
      await page.locator("body").evaluate((el) => el.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await track.click();
    await expect(page.getByText(/Cove speaker is shipped/)).toBeVisible({
      timeout: 40000,
    });
    await page.reload();
    if (width === 390) await page.getByRole("button", { name: "Menu" }).click();
    await page
      .getByRole("button", { name: /order status/i })
      .first()
      .click();
    await expect(page.getByText(/Cove speaker is shipped/)).toBeVisible();
  });
}
