"""Run the published CLIP case and ranking-depth exercise on an empty local database."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from local import database
from verify import check_depth, check_images, require

ROOT = Path(__file__).resolve().parent.parent


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="Trusted local oc-server executable")
    server = parser.parse_args().binary.resolve(strict=True)
    digest = sha256(server)
    published = json.loads((ROOT / "six.json").read_bytes())
    data = json.loads(
        subprocess.check_output(["node", "lab.mjs", "--vectors"], cwd=ROOT)
    )
    with database(server) as post:
        image_check = check_images(post, data, published)
        depth = check_depth(post)
    require(sha256(server) == digest, "Test binary changed during the run")
    report = {
        "server_sha256": digest,
        "lab_sha256": sha256(ROOT / "lab.mjs"),
        "mode": "temporary local database",
        "images": image_check,
        "depth": depth,
    }
    json.dump(report, sys.stdout, indent=2, allow_nan=False)
    print()


if __name__ == "__main__":
    main()
