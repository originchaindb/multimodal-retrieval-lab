import { readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { strict as assert } from "node:assert";
const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const data = JSON.parse(read("verification/local-result.json"));
assert.equal(
  createHash("sha256").update(read("lab.mjs")).digest("hex"),
  data.lab_sha256,
);
assert.equal(data.images.cases.length, 24);
assert(
  data.images.cases.every((c) =>
    c.actual.every((row) => row.score >= 0 && row.score <= 0.3),
  ),
);
assert.equal(data.depth.client_filter.length, 4);
const html = read("site/page.html")
  .replace("__LOGO__", () => read("site/logo.svg"))
  .replace("__STYLE__", () => read("site/style.css"))
  .replace("__DATA__", () => JSON.stringify(data).replaceAll("<", "\\u003c"))
  .replace("__LOGIC__", () => read("site/replay.js"));
assert(!/__([A-Z]+)__/.test(html));
const out = new URL("./dist/", import.meta.url);
mkdirSync(out, { recursive: true });
writeFileSync(new URL("index.html", out), html);
