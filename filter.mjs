import assert from "node:assert/strict";

// Highest score first. Only the green collection is in scope.
const hits = Array.from({ length: 30 }, (_, i) => ({
  id: "img-" + (i + 1),
  collection: [8, 13, 21].includes(i + 1) ? "green" : "blue",
}));
const allowed = (row) => row.collection === "green";
const ids = (rows) => rows.map((row) => row.id);
const expected = ids(hits.filter(allowed).slice(0, 3));

for (const depth of [3, 10, 20, 30]) {
  const found = ids(hits.slice(0, depth).filter(allowed).slice(0, 3));
  console.log([depth, found.length, found.join(", ")].join(" ").trimEnd());
}
assert.deepEqual(expected, ["img-8", "img-13", "img-21"]);
assert.equal(hits.slice(0, 3).filter(allowed).length, 0);
assert.deepEqual(ids(hits.filter((row) => row.collection === "absent")), []);
