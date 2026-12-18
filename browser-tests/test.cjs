const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const record = require("../verification/local-result.json");
(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1200, 390, 320]) {
      const page = await browser.newPage({ viewport: { width, height: 960 } });
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("request", (r) => {
        if (!r.url().startsWith("file:")) errors.push("Unexpected request");
      });
      await page.goto(pathToFileURL(process.cwd() + "/dist/index.html").href);
      page.setDefaultTimeout(3800);
      const fits = async () =>
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
      await fits();
      assert.match(await page.locator("#lead").innerText(), /corgi/);
      const group = { null: 0, pets: 1, other: 2, absent: 3 };
      for (const test of record.images.cases) {
        await page.selectOption("#query", test.q);
        await page
          .locator("#filters button")
          .nth(group[test.collection])
          .click();
        assert.deepEqual(
          await page.locator("#ranks b").allTextContents(),
          test.actual.map((r) => r.id),
        );
        assert.deepEqual(
          await page
            .locator("#ranks a.source")
            .evaluateAll((links) => links.map((a) => a.href.split("/").pop())),
          test.actual.map((r) => r.id),
        );
        assert.deepEqual(
          await page.locator("#ranks .value").allTextContents(),
          test.actual.map((r) => r.score.toFixed(4)),
        );
        assert.equal(
          await page.locator("#filters button[aria-pressed=true]").count(),
          1,
        );
        await fits();
      }
      await page.locator("#show-depth").focus();
      await page.keyboard.press("Enter");
      assert(await page.locator("#images").isHidden());
      for (const c of record.depth.client_filter) {
        await page
          .getByRole("button", { name: String(c.k), exact: true })
          .click();
        assert.equal(
          await page.locator("#late").innerText(),
          c.kept.join(", ") || "No green items",
        );
        assert.equal(
          await page.locator("#early").innerText(),
          "img-8, img-13, img-21",
        );
        assert.equal(await page.locator("#slots .kept").count(), c.k);
        assert.equal(
          await page.locator("#slots .eligible.kept").count(),
          c.kept.length,
        );
        await fits();
      }
      await page.click("#reset");
      assert.equal(await page.locator("#query").inputValue(), "a red bicycle");
      assert.equal(
        await page.locator("#ranks b").first().innerText(),
        "corgi.jpg",
      );
      assert.deepEqual(errors, []);
      console.log(
        width,
        "24 image cases, 4 cutoffs, keyboard navigation, reset, zero network calls OK",
      );
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
