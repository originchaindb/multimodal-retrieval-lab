import { createHash } from "node:crypto";
import {
  AutoTokenizer,
  AutoProcessor,
  CLIPTextModelWithProjection,
  CLIPVisionModelWithProjection,
  RawImage,
  env,
} from "@huggingface/transformers";
import { samples } from "./catalog.mjs";

env.cacheDir = "./cache";
const model = "Xenova/clip-vit-base-patch32";
const revision = "6b7c523703ae26e39be4b03774966f8571c7f523";
const options = {
  revision,
  dtype: "q8",
  session_options: { intraOpNumThreads: 2, interOpNumThreads: 1 },
};
const tokenizer = await AutoTokenizer.from_pretrained(model, { revision });
const processor = await AutoProcessor.from_pretrained(model, { revision });
const vision = await CLIPVisionModelWithProjection.from_pretrained(
  model,
  options,
);
const language = await CLIPTextModelWithProjection.from_pretrained(
  model,
  options,
);
const vector = (t) =>
  t
    .normalize(2, -1)
    .tolist()[0]
    .map((x) => Number(x.toFixed(6)));
const images = [],
  prompts = new Set(),
  queries = [];
try {
  for (const { id, collection, label, pixels } of samples()) {
    const input = await processor(new RawImage(pixels, 224, 224, 3));
    const { image_embeds } = await vision(input);
    images.push({
      id,
      collection,
      rgb_sha256: createHash("sha256").update(pixels).digest("hex"),
      embedding: vector(image_embeds),
    });
    prompts.add(
      "a drawing of " + (/^[aeiou]/.test(label) ? "an " : "a ") + label,
    );
  }
  for (const prompt of prompts) {
    const { text_embeds } = await language(tokenizer(prompt));
    queries.push({ prompt, embedding: vector(text_embeds) });
  }
  console.log(JSON.stringify({ model, revision, images, queries }));
} finally {
  await vision.dispose();
  await language.dispose();
}
