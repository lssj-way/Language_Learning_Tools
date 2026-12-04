import { expect, test, type Page } from "@playwright/test";

/** Walks through the completion criteria (spec §15) on desktop and phone viewports. */

const TEXTS = [
  { lang: "en", label: "English", text: "The Knudsen number is defined as Kn = λ/L, where λ is the mean free path [1].", word: "Knudsen" },
  { lang: "de", label: "Deutsch", text: "Leise flehen meine Lieder durch die Nacht zu dir.", word: "Lieder" },
  { lang: "it", label: "Italiano", text: "La donna è mobile qual piuma al vento.", word: "piuma" },
  { lang: "ja", label: "日本語", text: "東京で新しい言語を学び始めました。", word: "言語" },
];

async function createDoc(page: Page, title: string, text: string) {
  await page.goto("/documents/new");
  await page.getByLabel("文章（貼り付け）").fill(text);
  await page.getByLabel("タイトル").fill(title);
  await page.getByRole("button", { name: "保存して開く" }).click();
  await expect(page.getByTestId("reader")).toBeVisible();
}

test("home opens and shows mock status honestly", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /4言語の教材/ })).toBeVisible();
  await expect(page.getByTestId("mock-badge").first()).toBeVisible();
});

for (const t of TEXTS) {
  test(`${t.lang}: input, save, auto-detect, tap word, register vocab`, async ({ page }, info) => {
    const title = `${t.label} ${info.project.name} ${Date.now()}`;
    await page.goto("/documents/new");
    await page.getByLabel("文章（貼り付け）").fill(t.text);
    await expect(page.getByTestId("detected")).toContainText(t.label);
    await page.getByLabel("タイトル").fill(title);
    await page.getByRole("button", { name: "保存して開く" }).click();
    await expect(page.getByRole("heading", { name: title })).toBeVisible();
    await expect(page.getByLabel("原文の言語")).toHaveValue(t.lang);

    await page.locator(`[data-token="${t.word}"]`).first().click();
    const panel = page.getByTestId("word-panel");
    await expect(panel).toBeVisible();
    await expect(panel.getByRole("heading", { name: "文脈上の意味" })).toBeVisible();
    await expect(panel.getByTestId("mock-badge")).toHaveText("モック解析");
    await panel.getByTestId("add-vocab").click();
    await expect(panel.getByTestId("add-vocab")).toHaveText(/登録済み/);

    // persisted
    await page.goto("/documents");
    await expect(page.getByText(title)).toBeVisible();
  });
}

test("switch display language across all 4 languages and parallel view", async ({ page }) => {
  await createDoc(page, "Switch test", "La donna è mobile qual piuma al vento.");
  for (const label of ["English", "Deutsch", "日本語"]) {
    await page.getByRole("tab", { name: label }).click();
    await expect(page.getByTestId("translation").first()).toBeVisible();
    await expect(page.getByTestId("translation").first()).toContainText("MOCK");
  }
  await page.getByLabel("並列表示").check();
  await expect(page.getByTestId("sentence").first()).toBeVisible();
  await expect(page.getByTestId("translation").first()).toBeVisible();
  await page.getByRole("tab", { name: /原文/ }).click();
  await expect(page.getByTestId("translation")).toHaveCount(0);
});

test("multi-word technical term is selected as one unit", async ({ page }) => {
  await createDoc(page, "Term test", "The Boltzmann equation is solved with DSMC.");
  await page.locator('[data-token="equation"]').click();
  const panel = page.getByTestId("word-panel");
  await expect(panel.getByRole("heading", { name: "Boltzmann equation" })).toBeVisible();
  await expect(panel.getByRole("cell", { name: "ボルツマン方程式" })).toBeVisible();
});

test("sentence audio plays and word audio can be saved as a file", async ({ page }) => {
  await createDoc(page, "Audio test", "Leise flehen meine Lieder.");
  const tts = page.waitForResponse((r) => r.url().endsWith("/api/tts") && r.status() === 200);
  await page.getByRole("button", { name: "文を再生" }).first().click();
  const asset = await (await tts).json();
  expect(asset.format).toBe("mp3");
  expect(asset.size_bytes).toBeGreaterThan(1000);

  await page.locator('[data-token="Lieder"]').click();
  const panel = page.getByTestId("word-panel");
  await expect(panel.getByRole("heading", { name: "文脈上の意味" })).toBeVisible();
  const download = page.waitForEvent("download");
  await panel.getByRole("button", { name: /^WAV$/ }).click();
  const d = await download;
  expect(d.suggestedFilename()).toMatch(/\.wav$/);

  await page.goto("/audio");
  await expect(page.getByText("Leise flehen meine Lieder.").first()).toBeVisible();
});

test("vocabulary and review flow", async ({ page }) => {
  await createDoc(page, "Review test", "Il vento è forte.");
  await page.locator('[data-token="vento"]').click();
  await page.getByTestId("add-vocab").click();
  await expect(page.getByTestId("add-vocab")).toHaveText(/登録済み/);
  await page.goto("/vocab");
  await expect(page.getByTestId("vocab-item").filter({ hasText: "vento" })).toBeVisible();
  await page.goto("/review");
  await expect(page.getByTestId("review-card")).toBeVisible();
  await page.getByRole("button", { name: "答えを見る" }).click();
  await page.getByRole("button", { name: "良い" }).click();
});

test("layout adapts: side panel on desktop, bottom sheet on phone", async ({ page }, info) => {
  await createDoc(page, "Layout test", "Leise flehen meine Lieder.");
  await page.locator('[data-token="flehen"]').click();
  const aside = page.getByRole("complementary", { name: "単語詳細" });
  await expect(aside).toBeVisible();
  const box = (await aside.boundingBox())!;
  const vp = page.viewportSize()!;
  if (info.project.name === "iphone") {
    expect(box.x).toBeLessThan(2);
    expect(box.width).toBeGreaterThan(vp.width - 4);
    expect(box.y + box.height).toBeGreaterThan(vp.height - 4);
    await expect(page.getByRole("navigation", { name: "モバイルナビゲーション" })).toBeVisible();
  } else {
    expect(box.x).toBeGreaterThan(vp.width / 2);
    await expect(page.getByRole("navigation", { name: "メイン" })).toBeVisible();
  }
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("dark mode setting applies", async ({ page }) => {
  await page.goto("/settings");
  await page.getByRole("radio", { name: "ダーク" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.getByRole("radio", { name: "ライト" }).click();
  await expect(page.locator("html")).not.toHaveClass(/dark/);
});
