# Multimodal database benchmarks with OriginChainDB

Search 256 generated images with 32 text prompts. [Run the benchmark](benchmark/README.md), inspect the [recorded responses](benchmark/results.json) or replay one example with Python 3.11 or later.

```sh
git clone https://github.com/originchaindb/multimodal-retrieval-lab.git
cd multimodal-retrieval-lab
python3 -B verification/catalog.py
python3 -B verification/example.py --collection slate
```

CLIP created the text and image vectors. OriginChainDB ranked them by cosine similarity. The offline check recomputes the reference for each query from the included vectors and verifies every recorded ID, score and timing summary.

- All 480 timed requests matched the exhaustive top five in order, across three fresh local stores.
- A matching color and shape appeared first in 136 of the 160 distinct cases and within the first five in 157. This measures model relevance on these generated shapes.
- [Benchmark notes](benchmark/README.md) give the hardware, exact local engine build, stored results, timing boundaries and commands to run your own test.

For a photographic example, the [offline demo](https://github.com/originchaindb/multimodal-retrieval-lab/releases/tag/v1.0.0) includes a separate five-image experiment. [Recorded database results](verification/local-result.json) · [Reproduce the photo checks](REPRODUCE.md) · [Academy lesson](https://originchaindb.com/academy/#3502)

![The replay shows the closest photo for each of six prompts and four collection choices.](site/preview.png)

## Explore the five-photo replay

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

| Check                                 | Observation on the tested build                                                                                |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Five queries with a known target      | The target came first for each unrestricted query.                                                             |
| One missing item                      | A corgi ranked first for the bicycle prompt.                                                                   |
| Six prompts × four collection choices | All 24 ordered result sets matched the reference within 0.000001 for scores.                                   |
| Separate 30-vector experiment         | With the collection filter in the request, the three best eligible records had overall positions 8, 13 and 21. |
| One signed-out local request          | The local test server returned HTTP 401. Per-user file authorization requires separate testing.                |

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

## Five-photo setup

OriginChainDB performed these tests on 18 December 2026 using two fresh local stores on the same engineering build. The exact executable digest is in the [raw report](verification/local-result.json). The saved replay measures retrieval on this five-photo collection. The new catalog benchmark above uses its own generated images, engine digest and timings.

Read the [image search experiment](https://blogs.originchaindb.com/multimodal-database-image-text-search-clip/), the [filter order experiment](https://blogs.originchaindb.com/vector-search-filter-before-top-k/) or [try the filter lesson in Academy](https://originchaindb.com/academy/#2702).
