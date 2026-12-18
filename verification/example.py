"""Print the reference and measured results for one catalog query."""

import argparse
import json

from catalog import GROUPS, ROOT, read_inputs, reference
from verify import compare, require


def main():
    data, digest = read_inputs(ROOT / "catalog.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prompt",
        default=data["queries"][0]["prompt"],
        choices=[q["prompt"] for q in data["queries"]],
    )
    parser.add_argument("--collection", choices=GROUPS[1:])
    args = parser.parse_args()
    report = json.loads((ROOT / "results.json").read_bytes())
    require(report["catalog_sha256"] == digest, "Catalog mismatch")
    query = (args.prompt, args.collection)
    expected = next(
        scores for text, group, scores in reference(data) if (text, group) == query
    )
    sample = next(
        item
        for item in report["runs"][0]["requests"]
        if (item["prompt"], item["collection"]) == query
    )
    compare(sample["rows"], expected)
    print(args.prompt, "·", args.collection or "all collections", "· first store")
    print("Image ID                    OriginChainDB    Reference")
    for row, target in zip(sample["rows"], expected, strict=True):
        print(f"{row['id']:28} {row['score']:11.8f}  {target['score']:11.8f}")


if __name__ == "__main__":
    main()
