"use strict";
const byId = (id) => document.getElementById(id);
const record = JSON.parse(byId("record").textContent);
const queries = [...new Set(record.images.cases.map((row) => row.q))];
const presets = [
  ["All five", null],
  ["Pets", "pets"],
  ["Other images", "other"],
  ["Empty", "absent"],
];
const startQuery = "a red bicycle";
let collection = null;
let limit = 3;

function choices(group, labels, onChange) {
  const container = byId(group);
  for (const [name, value] of labels) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name;
    button.addEventListener("click", () => onChange(value));
    container.append(button);
  }
  return (selected) =>
    [...container.children].forEach((b, i) =>
      b.setAttribute("aria-pressed", String(labels[i][1] === selected)),
    );
}
const highlight = choices("filters", presets, (value) => {
  collection = value;
  renderImages();
});
const markLimit = choices(
  "limits",
  record.depth.client_filter.map((row) => [String(row.k), row.k]),
  (value) => {
    limit = value;
    renderDepth();
  },
);
function node(tag, style, text) {
  const n = document.createElement(tag);
  n.className = style;
  if (text !== undefined) n.textContent = text;
  return n;
}
function rankRow(row, i) {
  const result = node("li", "rank");
  const track = node("span", "track");
  const bar = node("span", "");
  bar.style.width = (100 * row.score) / 0.3 + "%";
  track.setAttribute("aria-hidden", "true");
  track.append(bar);
  const source = node("a", "source", row.id);
  source.href =
    "https://huggingface.co/datasets/Xenova/transformers.js-docs/blob/542437c29cc5273cfd29e25c77696f2b349badd7/" +
    encodeURIComponent(row.id);
  source.target = "_blank";
  source.rel = "noopener noreferrer";
  source.setAttribute(
    "aria-label",
    "View the original " + row.id + " on Hugging Face",
  );
  const name = node("b", "");
  name.append(source);
  result.append(
    node("span", "num", String(i + 1).padStart(2, "0")),
    name,
    track,
    node("span", "value", row.score.toFixed(4)),
  );
  return result;
}
function renderImages() {
  highlight(collection);
  const query = byId("query").value;
  const test = record.images.cases.find(
    (row) => row.q === query && row.collection === collection,
  );
  const [best] = test.actual;
  const target = test.target_in_full_corpus;
  const correct = best && best.id === target;
  const absent = target === null;
  const label = byId("tag");
  label.className = correct ? "tag ok" : "tag";
  label.textContent = !best
    ? "No rows"
    : correct
      ? "Target first"
      : absent
        ? "Missing object"
        : "Target excluded";
  byId("lead").textContent = !best
    ? "The filter matched nothing"
    : correct
      ? "The target came first"
      : best.id === "corgi.jpg" && absent
        ? "A corgi for a bicycle?"
        : "The closest remaining image";
  byId("summary").textContent = !best
    ? "No image belongs to this collection. The database returned an empty list."
    : correct
      ? "The expected image, " +
        target +
        ", ranked first. Compare its score to the best result for “a red bicycle.”"
      : absent
        ? "There is no bicycle in these five images. " +
          best.id +
          " scored highest among eligible items, even though it cannot answer the request."
        : "Changing the collection excluded " +
          target +
          ". The highest remaining score belongs to " +
          best.id +
          ".";
  const list = byId("ranks");
  list.replaceChildren(...test.actual.map(rankRow));
  if (!best) list.append(node("li", "empty", "0 eligible images"));
  byId("caption").textContent = best
    ? "Bars show 0 to 0.30 for this sample. Scores are rounded to four decimals. The full calculation used 512 dimensions."
    : "Try a different collection to see the ranked results.";
}
function renderDepth() {
  markLimit(limit);
  const direct = record.depth.database_filter.map((r) => r.id);
  const client = record.depth.client_filter.find((row) => row.k === limit);
  const all = record.depth.client_filter.find((row) => row.k === 30).raw;
  byId("slots").replaceChildren(
    ...all.map((row, index) =>
      node(
        "span",
        [
          index < limit ? "kept" : "",
          direct.includes(row.id) ? "eligible" : "",
        ].join(" "),
        index + 1,
      ),
    ),
  );
  byId("depthTitle").textContent =
    client.kept.length + " of 3 items kept after the cutoff";
  byId("depthSummary").textContent =
    "Take the first " +
    limit +
    " results, then keep green items. Compare with asking for the three best green items directly.";
  byId("early").textContent = direct.join(", ");
  byId("late").textContent = client.kept.join(", ") || "No green items";
}
function show(which) {
  for (const key of ["images", "depth"]) {
    byId(key).hidden = which !== key;
    byId("show-" + key).setAttribute("aria-pressed", String(key === which));
  }
  byId("guide").href =
    "https://blogs.originchaindb.com/" +
    (which === "images"
      ? "multimodal-database-image-text-search-clip/"
      : "vector-search-filter-before-top-k/");
}
function reset() {
  byId("query").value = startQuery;
  collection = null;
  limit = 3;
  renderImages();
  renderDepth();
  show("images");
}
for (const text of [startQuery, ...queries.filter((q) => q !== startQuery)])
  byId("query").add(new Option(text, text));
byId("query").addEventListener("change", renderImages);
byId("show-images").addEventListener("click", () => show("images"));
byId("show-depth").addEventListener("click", () => show("depth"));
byId("reset").addEventListener("click", reset);
reset();
