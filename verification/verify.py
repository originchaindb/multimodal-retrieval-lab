"""Compare results from a local oc-server to exhaustive cosine scores."""

from math import fsum, isfinite, sqrt

GROUPS = {
    "cats.jpg": "pets",
    "corgi.jpg": "pets",
    "airport.jpg": "other",
    "bread.png": "other",
    "butterfly.jpg": "other",
}
EPSILON = 1e-6


def require(condition, label):
    if not condition:
        raise ValueError(label)


def norm(vector):
    return sqrt(fsum(x * x for x in vector))


def cosine(left, right):
    dot = fsum(a * b for a, b in zip(left, right, strict=True))
    return dot / (norm(left) * norm(right))


def compare(actual, expected):
    require(
        [row["id"] for row in actual] == [row["id"] for row in expected],
        "Incomplete, extra, or misordered matches",
    )
    errors = [
        abs(a["score"] - b["score"]) for a, b in zip(actual, expected, strict=True)
    ]
    require(
        all(isfinite(error) and error <= EPSILON for error in errors),
        "Cosine score outside tolerance",
    )
    return max(errors, default=0.0)


def topk(post, table, vector, k, collection=None, guest=False):
    body = {"query": vector, "k": k, "dim": len(vector), "metric": "cosine"}
    if collection:
        body["filter"] = {"collection": collection}
    return post(table + "/topk", body, guest=guest)


def check_images(post, data, published):
    images, queries = data["images"], data["queries"]
    require(
        len(images) == 5 and {item["id"] for item in images} == set(GROUPS),
        "Unexpected image set",
    )
    require(
        len(queries) == len(published) == 6
        and {query["target"] for query in queries} == set(GROUPS) | {None},
        "Expected five targets and one missing object",
    )
    for item in images + queries:
        require(
            len(item["embedding"]) == 512 and abs(norm(item["embedding"]) - 1) < 1e-5,
            "Expected normalized 512-dimensional embeddings",
        )
    for image in images:
        post(
            "images/put",
            dict(
                **image,
                dim=512,
                metric="cosine",
                metadata={"collection": GROUPS[image["id"]]},
            ),
        )
    cases = []
    for query, reference in zip(queries, published, strict=True):
        require(
            (query["q"], query["target"]) == (reference["q"], reference["target"]),
            "Queries differ from the published example",
        )
        vec = query["embedding"]
        ranking = sorted(
            (
                {"id": image["id"], "score": cosine(vec, image["embedding"])}
                for image in images
            ),
            key=lambda row: -row["score"],
        )
        require(
            [row["id"] for row in ranking] == [r[0] for r in reference["ranked"]],
            "Recomputed CLIP order differs from recorded order",
        )
        for collection, k in [(None, 5), ("pets", 2), ("other", 2), ("absent", 2)]:
            expected = [
                row
                for row in ranking
                if collection is None or GROUPS[row["id"]] == collection
            ][:k]
            raw = topk(post, "images", vec, k, collection)
            cases.append(
                {
                    "q": query["q"],
                    "target_in_full_corpus": query["target"],
                    "collection": collection,
                    "k": k,
                    "actual": raw,
                    "expected": expected,
                    "max_error": compare(raw, expected),
                }
            )
    guest = topk(post, "images", queries[0]["embedding"], 5, guest=True)
    require(guest in (401, 403), "Expected a signed-out query to be refused")
    return {"signed_out_http_status": guest, "cases": cases}


def check_depth(post):
    """Give each of thirty unit vectors a strictly decreasing cosine to [1, 0]."""
    matches = [8, 13, 21]
    full = []
    for n in range(1, 31):
        value = 1 - n / 32
        key = f"img-{n}"
        full.append({"id": key, "score": value})
        post(
            "depth/put",
            {
                "id": key,
                "dim": 2,
                "metric": "cosine",
                "embedding": [value, sqrt(1 - value * value)],
                "metadata": {"collection": "green" if n in matches else "blue"},
            },
        )
    wanted = [full[n - 1] for n in matches]
    direct = topk(post, "depth", [1, 0], 3, "green")
    compare(direct, wanted)
    late = []
    for k in (3, 10, 20, 30):
        raw = topk(post, "depth", [1, 0], k)
        compare(raw, full[:k])
        kept = [
            row["id"] for row in raw if row["id"] in {item["id"] for item in wanted}
        ]
        require(
            kept == [f"img-{n}" for n in matches if n <= k], "Wrong retrieval depth"
        )
        late.append({"k": k, "kept": kept, "raw": raw})
    return {"database_filter": direct, "client_filter": late}
