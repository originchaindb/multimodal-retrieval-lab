"""Independent exhaustive cosine reference and offline audit of timed top-five queries."""

import hashlib
import json
from collections import Counter
from math import ceil
from pathlib import Path

from verify import compare, cosine, norm, require

ROOT = Path(__file__).resolve().parents[1] / "benchmark"
GROUPS = (None, "paper", "slate", "mist", "sand")
STORES = 3
K = 5


def read_inputs(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    images, queries = data["images"], data["queries"]
    require(
        len(images)
        == len({i["id"] for i in images})
        == len({i["rgb_sha256"] for i in images})
        == 256,
        "Image set",
    )
    require(
        Counter(i["collection"] for i in images) == {g: 64 for g in GROUPS[1:]},
        "Collection sizes",
    )
    require(len(queries) == len({q["prompt"] for q in queries}) == 32, "Prompt set")
    for item in images + queries:
        v = item["embedding"]
        require(len(v) == 512 and abs(norm(v) - 1) < 0.00002, "Normalized CLIP vector")
    return data, hashlib.sha256(raw).hexdigest()


def cases(data):
    for q in data["queries"]:
        for collection in GROUPS:
            yield q, collection


def reference(data):
    for q, group in cases(data):
        scores = [
            {"id": i["id"], "score": cosine(q["embedding"], i["embedding"])}
            for i in data["images"]
            if group is None or i["collection"] == group
        ]
        scores.sort(key=lambda item: (-item["score"], item["id"]))
        yield q["prompt"], group, scores[:K]


def stats(times):
    times = sorted(times)

    def percentile(p):
        return round(times[ceil(len(times) * p / 100) - 1] / 1e6, 3)

    return {"requests": len(times), "p50_ms": percentile(50), "p95_ms": percentile(95)}


def audit(data, digest, report):
    require(
        report["catalog_sha256"] == digest and report["k"] == K, "Catalog or k mismatch"
    )
    require(len(report["runs"]) == STORES, "Expected three stores")
    expected = list(reference(data))
    times = {g: [] for g in GROUPS}

    # Count each prompt/collection pair once, using the independent ranking.
    def hits(n):
        return sum(
            any(
                row["id"].startswith("-".join(prompt.split()[-2:]) + "-")
                for row in rows[:n]
            )
            for prompt, _, rows in expected
        )

    maximum = 0.0
    for run in report["runs"]:
        require(
            run["guest_status"] in (401, 403) and run["empty"] == [], "Control queries"
        )
        for record, (prompt, group, rows) in zip(
            run["requests"], expected, strict=True
        ):
            require(
                record["prompt"] == prompt and record["collection"] == group,
                "Request order or filter",
            )
            ns = record["elapsed_ns"]
            require(type(ns) is int and ns > 0, "Duration")
            maximum = max(maximum, compare(record["rows"], rows))
            times[group].append(ns)
    return {
        "all": stats([t for batch in times.values() for t in batch]),
        "unfiltered": stats(times[None]),
        "filtered": stats([t for g in GROUPS[1:] for t in times[g]]),
        "cases": len(expected),
        "label_at_1": hits(1),
        "label_in_5": hits(5),
        "max_absolute_score_error": maximum,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "catalog.json")
    parser.add_argument("--report", type=Path, default=ROOT / "results.json")
    args = parser.parse_args()
    result = json.loads(args.report.read_bytes())
    checked = audit(*read_inputs(args.catalog), result)
    require(checked == result["summary"], "Summary differs from raw measurements")
    print(json.dumps(checked, indent=2))
