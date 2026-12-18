import {
  AutoTokenizer,
  AutoProcessor,
  CLIPTextModelWithProjection,
  CLIPVisionModelWithProjection,
  RawImage,
  env,
} from "@huggingface/transformers";
env.cacheDir = "./cache";
const id = "Xenova/clip-vit-base-patch32";
const revision = "6b7c523703ae26e39be4b03774966f8571c7f523";
const source =
  "https://huggingface.co/datasets/Xenova/transformers.js-docs/resolve/542437c29cc5273cfd29e25c77696f2b349badd7/";
const labels = [
  ["airport.jpg", "an airport seen from above"],
  ["bread.png", "a loaf of bread"],
  ["butterfly.jpg", "an insect with colorful wings"],
  ["cats.jpg", "two cats"],
  ["corgi.jpg", "a small dog with short legs"],
];
const options = {
  revision,
  dtype: "q8",
  session_options: { intraOpNumThreads: 2, interOpNumThreads: 1 },
};
const tokenizer = await AutoTokenizer.from_pretrained(id, { revision });
const processor = await AutoProcessor.from_pretrained(id, { revision });
const vision = await CLIPVisionModelWithProjection.from_pretrained(id, options);
const language = await CLIPTextModelWithProjection.from_pretrained(id, options);
const vectors = [];
for (const [name] of labels) {
  const { image_embeds } = await vision(
    await processor(await RawImage.read(source + name)),
  );
  vectors.push(image_embeds.normalize(2, -1).tolist()[0]);
}
const scores = [];
const queries = [];
for (const [target, q] of [...labels, [null, "a red bicycle"]]) {
  const { text_embeds } = await language(tokenizer(q));
  const v = text_embeds.normalize(2, -1).tolist()[0];
  queries.push({ q, target, embedding: v });
  const ranked = vectors
    .map((w, i) => [labels[i][0], w.reduce((s, x, k) => s + x * v[k], 0)])
    .sort((a, b) => b[1] - a[1]);
  scores.push({
    q,
    target,
    dim: v.length,
    ranked,
    first: target === ranked[0][0],
  });
}
// The optional verifier reads in-memory embeddings over a local pipe.
const result = process.argv.includes("--vectors")
  ? {
      images: labels.map(([id], i) => ({ id, embedding: vectors[i] })),
      queries,
    }
  : scores;
console.log(JSON.stringify(result, null, 2));
await vision.dispose();
await language.dispose();
