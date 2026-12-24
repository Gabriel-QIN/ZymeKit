"""Read the public 1UBI structure from a local snapshot, with no network by default."""

import argparse
import json

from api import run

request = {
    "accession": "1UBI",
    "file_format": "mmcif",
    "chain": "A",
    "source": "offline",
    "include_coordinates": False,
    "timeout_seconds": 30,
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format", choices=("mmcif", "pdb"), default=request["file_format"]
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Request 1UBI from RCSB through HTTPS_PROXY",
    )
    options = parser.parse_args()
    query = {**request, "file_format": options.format}
    if options.refresh:
        query["source"] = "refresh"
    result = run(**query)
    assert result["accession"] == "1UBI" and result["atoms"] == 683
    print(json.dumps(result, allow_nan=False, indent=2))
