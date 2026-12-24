import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const DETAIL = "/a/iphone_18_pro";

for (const colorScheme of ["light", "dark"] as const) {
  for (const path of ["/", DETAIL, "/ops", "/a/no-such-analysis"]) {
    test(`${path} 접근성 (${colorScheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme });
      await page.goto(path);
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
    });
  }
}

test("다른 충돌로 넘기고, 그 댓글창으로 들어간다", async ({ page }) => {
  await page.goto("/");
  const hero = page.getByLabel("댓글창에서 맞붙은 두 의견");
  const before = await hero.innerText();
  await hero.getByRole("button", { name: "다른 댓글창 보기" }).click();
  expect(await hero.innerText()).not.toBe(before);
  await hero.getByRole("link").click();
  await expect(page.getByRole("heading", { name: "정면으로 부딪친 의견" })).toBeVisible();
});

test("의견을 고르면 근거 댓글이 바뀌고, 목록에서 찾을 수 있다", async ({ page }) => {
  await page.goto(DETAIL);
  const panel = page.getByRole("complementary");
  const claim = page.locator("button[aria-pressed=false]").first();
  const text = await claim.innerText();
  await claim.click();
  await expect(panel.getByRole("heading", { level: 2 })).toHaveText(text);
  await expect(panel).toContainText("근거가 된 실제 댓글");
  await page.getByRole("searchbox").fill("없는말없는말");
  await expect(page.getByText("찾는 말이 들어간 의견이 없어요")).toBeVisible();
});

test("잘못된 주소는 바로 알려주고, 올바른 주소는 내 분석에 남는다", async ({ page }) => {
  await page.goto("/");
  const url = page.getByLabel("유튜브 영상 주소");
  await url.fill("https://example.com");
  await page.getByRole("button", { name: "분석", exact: true }).click();
  await expect(page.locator("form").getByRole("alert")).toContainText("YouTube 영상 주소가 아니에요");
  await url.fill("https://youtu.be/dQw4w9WgXcQ");
  await page.getByRole("button", { name: "분석", exact: true }).click();
  await page.waitForURL(/\/a\/[0-9a-f-]{36}$/);
  await page.goto("/");
  await expect(page.locator("#mine")).toContainText("dQw4w9WgXcQ");
});

test("공유용 그림이 만들어진다", async ({ request }) => {
  const res = await request.get(`${DETAIL}/opengraph-image`);
  expect(res.headers()["content-type"]).toBe("image/png");
});
