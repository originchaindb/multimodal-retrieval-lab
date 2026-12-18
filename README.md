# Multimodal database lab for image and text search

What happens when you search for **a red bicycle** in a collection that has no bicycles? In this [OriginChainDB](https://originchaindb.com/) example the closest image was a corgi. The score was 0.2213, close to a genuine airport match at 0.2253. A high-ranking result can still be the wrong answer.

[Download the offline demo](https://github.com/originchaindb/multimodal-retrieval-lab/releases/latest) · [Recorded database results](verification/local-result.json) · [Reproduce the checks](REPRODUCE.md) · [Academy lesson](https://originchaindb.com/academy/#3502)

![The missing bicycle query ranks a corgi first. The controls switch between six prompts and four collections.](site/preview.png)

## Try it without an account

Download the HTML file from Releases and open it in a browser. You can also build it from this repository using Node.js 24.

```sh
git clone https://github.com/originchaindb/multimodal-retrieval-lab.git
cd multimodal-retrieval-lab
node build.mjs
```

Open `dist/index.html`. Everything needed for the replay is in that file. Following an image link opens the original sample on Hugging Face. The demo sends no database queries.

1. Start with **a red bicycle**. Try **an airport seen from above** and compare the scores.
2. Choose **two cats**, then change the collection from **Pets** to **Other images**. The desired photograph is now ineligible. **Empty** returns no records.
3. Select **Filter order**. Restricting the database request to the green collection returns three eligible items. Taking an unfiltered top three and removing the others returns zero. Increase the limit to 10, 20 and 30 to recover one, two and three items.

## Which part did the database perform?

[CLIP](https://huggingface.co/Xenova/clip-vit-base-patch32) encoded five public [sample images](https://huggingface.co/datasets/Xenova/transformers.js-docs/tree/542437c29cc5273cfd29e25c77696f2b349badd7) and six prompts into 512-dimensional vectors outside the database. The [encoding script](lab.mjs) pins the model and image revisions. OriginChainDB stored the image vectors and their collection metadata, then searched them using the supplied text vectors and cosine similarity. Python calculated an independent reference over every eligible image.

| Check | Observation on the tested build |
| --- | --- |
| Five queries with a known target | The target came first for each unrestricted query. |
| One missing item | A corgi ranked first for the bicycle prompt. |
| Six prompts × four collection choices | All 24 ordered result sets matched the reference within 0.000001 for scores. |
| Separate 30-vector experiment | With the collection filter in the request, the three best eligible records had overall positions 8, 13 and 21. |
| One signed-out local request | The local test server returned HTTP 401. Per-user file authorization requires separate testing. |

## Verify the results

With Python 3.11 or later, run the following from the repository root. Both commands use the standard library and the saved records.

```sh
python3 -B -m unittest discover -s verification
python3 -B verification/replay.py
```

For a stronger check, regenerate the vectors and scores from the pinned inputs. This optional step downloads the model and images. It uses no database or credentials.

```sh
npm ci --ignore-scripts
python3 -B verification/replay.py --reencode
```

[Reproduction instructions](REPRODUCE.md) also describe how to rerun the actual database experiment with a compatible local development executable. The repository contains the client code and results. The database binary, images and model weights are excluded. See the [vector API quickstart](https://originchaindb.com/docs/vector/quickstart/) and [metadata filters](https://originchaindb.com/docs/vector/#filtered) for the request format.

## Limits

OriginChainDB performed these tests on 18 December 2026 using two fresh local stores on the same engineering build. The exact executable digest is in the [raw report](verification/local-result.json). The data is deliberately small. It cannot establish performance at scale, the quality of a production model, a universal confidence threshold, or how this database compares with others. Automated checks replay recorded outputs. They do not run a production database.

Read the [image search experiment](https://blogs.originchaindb.com/multimodal-database-image-text-search-clip/), the [filter order experiment](https://blogs.originchaindb.com/vector-search-filter-before-top-k/) or [try the filter lesson in Academy](https://originchaindb.com/academy/#2702).
