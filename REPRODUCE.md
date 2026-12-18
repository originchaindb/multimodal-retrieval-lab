# OriginChainDB image retrieval checks

Two experiments separate the work of an embedding model from the work of a database. The [image guide](https://blogs.originchaindb.com/multimodal-database-image-text-search-clip/) and [filter guide](https://blogs.originchaindb.com/vector-search-filter-before-top-k/) describe the results. The corresponding Academy lessons are [Search images using a sentence](https://originchaindb.com/academy/#3502) and [Filter before ranking](https://originchaindb.com/academy/#2702).

## What to look for

For the five known objects, the expected image came first. For “a red bicycle,” the top image was a corgi. A nearest match can still be a bad answer. Nothing in the five-image test estimates production accuracy. The filtered queries test metadata selection. A separate request without authentication was refused. Customer permissions, scale, video, production deployment, and performance comparisons are outside this check.

| Experiment | Input | Observed result |
| --- | --- | --- |
| Model | Five images, six text prompts, 512 numbers per embedding | Both local CLIP runs have identical rankings and scores in `six.json` and `six-replay.json`. |
| Database | Six queries on a fresh local OriginChainDB instance, each with no restriction and then with three collection filters | All 24 rankings matched independent exhaustive cosine calculations. Every score difference was below 0.000001. All six absent collections returned an empty list. The signed-out request returned HTTP 401. |
| Candidate depth | Thirty two-dimensional synthetic vectors with three eligible records | A database filter at k = 3 returned positions 8, 13, 21. Applying a filter to the first 3, 10, 20 and 30 unfiltered candidates returned 0, 1, 2 and 3 eligible records. |

## Inspect the saved results offline

Use Python 3.11 or later and Node.js 24. These checks use only the bundled files.

```sh
node filter.mjs
python3 -B verification/replay.py
python3 -B -m unittest discover -s verification
```

The result in `verification/local-result.json` records the engineering executable’s SHA-256, the image script digest, the actual database rows and independent expected values. Two fresh stores produced identical reports on 18 December 2026. The reported SHA identifies the tested binary. It does not identify a deployed customer version. The tests validate the saved cases, including deliberate row loss, incorrect order, invalid scores and an extra result for an empty set.

## Regenerate the image vectors

The recorded runs used Node.js 24.24.0 and npm. In the extracted directory run

```sh
npm ci --ignore-scripts
node lab.mjs > my-results.json
```

The first run downloads pinned CLIP model files and five public sample images from Hugging Face. Exact source URLs and revisions are in `lab.mjs`. The model runs locally and caches weights in `./cache`. Compare the output with `six.json`. Numerical rounding can vary. The sixth target is null because the sample contains no bicycle. These model scores require no database.

## Repeat the database check

Use a trusted local OriginChainDB development executable supporting the vector-table API and file-based test configuration. The archive omits the executable, the model weights, image files, and embedding payloads. The recorded Python version was 3.15.3. The Python code uses the standard library.

```sh
python3 -B verification/run.py /path/to/oc-server > my-database-results.json
```

The runner calls the image script with `--vectors`, then starts the supplied executable on a temporary loopback port with an empty data directory and a random local test credential. The script accepts no remote database address. It stops its child process and removes the temporary store on exit. It checks the executable digest before and after each run. The two-dimensional synthetic example is stored in a separate collection.

The full-corpus request uses k = 5. Filtered requests use k = 2 for pets, other images and an absent collection. The Python reference first restricts the candidate set and then calculates cosine similarity over every eligible item. The test compares IDs in order and applies an absolute score tolerance of 0.000001. A missing object and an empty collection are different cases. A useful next step is to test application access rules and missing-item decisions on a larger, held-out collection.

## Browser tests

Use Node.js 24 to build the standalone HTML. The browser test has its own dependencies. It compares every displayed image ID and score with the saved response, changes all four cutoffs and checks keyboard navigation, reset, the empty state and horizontal overflow at three widths.

```sh
node build.mjs
npm ci --prefix browser-tests --ignore-scripts
browser-tests/node_modules/.bin/playwright install --only-shell chromium
node browser-tests/test.cjs
```

## Interpreting numerical differences

The model script sums dot products of normalized vectors. The Python reference recomputes the norms before dividing. Floating point rounding can therefore give slightly different errors for the two checks. Both use the same 0.000001 absolute tolerance. The saved database report uses the Python reference. The optional `--reencode` path compares the freshly generated model scores directly with the recorded database rows.
