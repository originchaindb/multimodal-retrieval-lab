"""Check recorded database returns against a full ranking of the eligible images."""

import argparse
import json
import subprocess
from pathlib import Path

from verify import compare, require

ROOT = Path(__file__).resolve().parent.parent
PETS = {"cats.jpg", "corgi.jpg"}
OTHER = {"bread.png", "airport.jpg", "butterfly.jpg"}
COLLECTIONS = {None: PETS | OTHER, "pets": PETS, "other": OTHER, "absent": set()}


def reconcile(scores, report):
    prompts = {item["q"]: item for item in scores}
    require(len(prompts) == len(scores) == 6, "Expected six distinct prompts")
    expected_keys = {(q, name) for q in prompts for name in COLLECTIONS}
    errors = []
    for case in report["images"]["cases"]:
        q, collection = case["q"], case["collection"]
        require((q, collection) in expected_keys, "Unexpected or duplicate ranking")
        expected_keys.remove((q, collection))
        score = prompts[q]
        rows = score["ranked"]
        require(
            len(rows) == 5 and {key for key, _ in rows} == PETS | OTHER,
            "Invalid corpus",
        )
        require(score["dim"] == 512, "Unexpected vector dimension")
        require(
            score["target"] == case["target_in_full_corpus"], "Query target differs"
        )
        k = 5 if collection is None else 2
        require(k == case["k"], "Wrong result limit")
        eligible = [
            {"id": key, "score": value}
            for key, value in rows
            if key in COLLECTIONS[collection]
        ]
        expected = sorted(eligible, key=lambda item: -item["score"])[:k]
        errors.append(compare(case["actual"], expected))
    require(not expected_keys, "Missing ranking")
    return max(errors)


def verify_depth(report):
    depth = report["depth"]
    rows = [{"id": f"img-{n}", "score": 1 - n / 32} for n in range(1, 31)]
    eligible = [rows[n - 1] for n in (8, 13, 21)]
    compare(depth["database_filter"], eligible)
    trials = depth["client_filter"]
    require([t["k"] for t in trials] == [3, 10, 20, 30], "Missing or reordered cutoffs")
    for trial in trials:
        prefix = rows[: trial["k"]]
        compare(trial["raw"], prefix)
        require(
            [row["id"] for row in prefix if row in eligible] == trial["kept"],
            "Wrong cutoff",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reencode", action="store_true", help="Download pinned inputs and rerun CLIP"
    )
    options = parser.parse_args()
    if options.reencode:
        scores = json.loads(subprocess.check_output(["node", "lab.mjs"], cwd=ROOT))
    else:
        scores = json.loads((ROOT / "six.json").read_bytes())
    report = json.loads((ROOT / "verification/local-result.json").read_bytes())
    error = reconcile(scores, report)
    verify_depth(report)
    print("24 ranked lists and 4 cutoffs matched.")
    print(
        "Largest absolute difference from the reference scores:", format(error, ".3g")
    )


if __name__ == "__main__":
    main()
