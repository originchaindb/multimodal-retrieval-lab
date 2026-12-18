import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { samples } from "./catalog.mjs";

test("the generated drawings reproduce all published IDs, filters, pixel hashes and labels", () => {
  const catalog = JSON.parse(
    readFileSync(new URL("catalog.json", import.meta.url)),
  );
  const labels = new Set();
  let count = 0;
  for (const { id, collection, label, pixels } of samples()) {
    const image = catalog.images[count++];
    assert.equal(id, image.id);
    assert.equal(collection, image.collection);
    assert.equal(pixels.length, 224 * 224 * 3);
    assert.equal(
      createHash("sha256").update(pixels).digest("hex"),
      image.rgb_sha256,
    );
    labels.add(label);
  }
  assert.equal(count, 256);
  assert.equal(labels.size, 32);
  assert.deepEqual(
    catalog.queries.map((q) => q.prompt.split(" ").slice(-2).join(" ")),
    [...labels],
  );
});
