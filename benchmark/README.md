# Text-to-image retrieval benchmark

OriginChainDB ran this experiment on 18 December 2026. The query “a drawing of a red circle” illustrates a practical choice. Search all 256 images or request just the 64 drawings on a slate background. A collection filter travels with the query. The engine returns up to five IDs and cosine scores.

## Try two examples

From the repository root, use Python 3.11 or later. The standard library and bundled data are enough for this offline replay.

```sh
python3 -B verification/example.py
python3 -B verification/example.py --collection slate
python3 -B verification/example.py --prompt "a drawing of a blue square" --collection mist
python3 -B verification/catalog.py
python3 -B -m unittest discover -s verification
```

The example prints recorded scores from the first store next to a fresh calculation over every eligible image. The full audit reads [the catalog](catalog.json) and [the raw results](results.json). It checks input identity, normalized vectors, query coverage, ordered IDs, each score, timing summaries and the control requests.

## What the numbers measure

| Query scope    | Timed requests | Median (ms) | p95 (ms) |
| -------------- | -------------: | ----------: | -------: |
| All requests   |            480 |       0.381 |    0.603 |
| Full catalog   |             96 |       0.345 |    0.636 |
| One collection |            384 |       0.384 |    0.603 |

One Python client connected to a local OriginChainDB process over loopback HTTP. The client used a fresh connection per request. The timer covers JSON encoding, connection setup, database retrieval, reading and decoding the response, and closing the connection. Model encoding and loading happen before timing. For each row, we pooled the durations across three stores and used the nearest rank, counting from one, rounded to three decimal places in milliseconds. These are local measurements for this machine and workload.

**Retrieval agreement.** All 480 searches matched the exhaustive cosine reference at every rank. The audit checked 2,400 returned scores within 0.000001 absolute error. Each store returned an empty list for the empty collection and HTTP 401 for a signed-out request. The two controls per store are separate from timings.

**Label relevance.** Across 160 distinct prompt and collection pairs, the requested color and shape ranked first in 136 cases and appeared in the top five in 157. A label match requires both attributes. We count each case once using the reference ranking. The labels describe the generated drawings. The retrieval test checks the database against the supplied vectors.

## How to repeat it

[Generate the catalog](catalog.mjs) using eight colors, four shapes, two sizes and four background collections. The [encoder](encode.mjs) uses [CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523) with q8 weights, Transformers.js 3.8.1 and Node.js 24.24.0. It encodes 224 × 224 RGB samples and 32 prompts into 512-dimensional vectors, normalizes them and rounds each coordinate to six decimal places. The catalog records a SHA-256 digest for every set of raw RGB pixels.

```sh
npm ci --ignore-scripts
node benchmark/encode.mjs > my-catalog.json
```

This downloads pinned model files on the first run. We reproduced the same catalog digest twice on the recorded machine. For a direct replay use the bundled catalog. Runtime and processor choices can affect floating-point rounding.

### Measure a fresh database

Supply your own compatible local OriginChainDB executable for this step. The [runner](../verification/measure.py) uses [temporary loopback stores](../verification/local.py), random local test credentials and a fresh directory on each run. It stops its child processes and removes those stores when done. Each store receives all 256 vectors, two controls, 160 warm-up searches and 160 timed searches in fixed order. Each prompt runs against all images, then paper, slate, mist and sand. The independent reference applies the collection predicate before ranking and checks every result.

```sh
python3 -B verification/measure.py /path/to/oc-server > my-results.json
python3 -B verification/catalog.py --report my-results.json
```

To run with your regenerated embeddings, add `--catalog my-catalog.json` to both Python commands. The runner checks each run against the supplied catalog and reports fresh timings. The offline audit checks the recorded numbers and their arithmetic. A new run measures elapsed time on your setup.

### Recorded environment

- Apple M6, 12 CPU cores, 32 GiB RAM, macOS 27.0 Arm64, Python 3.15.3, Rust 1.96.0.
- Engine source revision `c74314d494996ba22802ab3a29838ea64e1cb5dc`, compiled locally using the release profile with default features disabled. The public lab contains the generator, client, reference and measurements. The engine is supplied separately.
- Executable SHA-256 `30b9572a0041266e8021feba7a6d2e9697009000a68191a3b712037d84fcb00f`.
- Catalog SHA-256 `432da9fbbfa1be784f2fe3bf4ee936107b18bec73de144b5393c2280098fdf66`.
- In-memory storage with a temporary data directory, default write-ahead log fsync on every append, two Tokio workers and an 8 MiB minimum Rust thread stack. Local measurements share the development machine with other processes.

See the [OriginChainDB benchmark report](https://originchaindb.com/benchmarks) and [vector quickstart](https://originchaindb.com/docs/vector/quickstart/).
