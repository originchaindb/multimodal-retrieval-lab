"""Run the complete catalog experiment in three fresh loopback stores."""

import argparse
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

from catalog import ROOT, STORES, K, audit, cases, read_inputs
from local import database
from run import sha256
from verify import require, topk


def measure(post, data):
    for image in data["images"]:
        post(
            "catalog/put",
            {
                "id": image["id"],
                "embedding": image["embedding"],
                "dim": 512,
                "metric": "cosine",
                "metadata": {"collection": image["collection"]},
            },
        )
    sample = data["queries"][0]["embedding"]
    guest = topk(post, "catalog", sample, K, guest=True)
    empty = topk(post, "catalog", sample, K, "empty")
    require(guest in (401, 403) and empty == [], "Controls")
    for query, group in cases(data):
        topk(post, "catalog", query["embedding"], K, group)
    requests = []
    for query, group in cases(data):
        vector = query["embedding"]
        start = perf_counter_ns()
        rows = topk(post, "catalog", vector, K, group)
        elapsed = perf_counter_ns() - start
        requests.append(
            {
                "prompt": query["prompt"],
                "collection": group,
                "elapsed_ns": elapsed,
                "rows": rows,
            }
        )
    return {"guest_status": guest, "empty": empty, "requests": requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="Trusted local oc-server executable")
    parser.add_argument("--catalog", type=Path, default=ROOT / "catalog.json")
    args = parser.parse_args()
    server = args.binary.resolve(strict=True)
    binary_digest = sha256(server)
    data, digest = read_inputs(args.catalog)
    report = {
        "started_utc": datetime.now(UTC).isoformat(),
        "server_sha256": binary_digest,
        "catalog_sha256": digest,
        "python": platform.python_version(),
        "arch": platform.machine(),
        "k": K,
        "runs": [],
    }
    for _ in range(STORES):
        with database(server) as post:
            report["runs"].append(measure(post, data))
    require(sha256(server) == binary_digest, "Engine changed during the experiment")
    report["summary"] = audit(data, digest, report)
    json.dump(report, sys.stdout, allow_nan=False, indent=2)
    print()


if __name__ == "__main__":
    main()
