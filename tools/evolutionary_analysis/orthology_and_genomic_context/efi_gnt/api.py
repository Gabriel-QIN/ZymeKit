"""Count supplied neighbor observations using the official EFI GND reader."""

import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict


class Record(TypedDict):
    item_id: str
    neighbors: list[str]


class Count(TypedDict):
    item_id: str
    neighbor_count: int


def run(records: list[Record], timeout: int = 30) -> dict[str, list[Count]]:
    """Load one existing neighborhood table into a temporary GND database."""
    if type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("Timeout must be 1 to 120 seconds")
    if not isinstance(records, list) or not 1 <= len(records) <= 100:
        raise ValueError("Expected 1 to 100 records")
    seen = set()
    for row in records:
        if not isinstance(row, dict) or row.keys() != {"item_id", "neighbors"}:
            raise ValueError("Each record needs item_id and neighbors")
        if not isinstance(row["neighbors"], list) or len(row["neighbors"]) > 100:
            raise ValueError("Expected a list of up to 100 neighbors per record")
        for label in [row["item_id"], *row["neighbors"]]:
            if not isinstance(label, str) or not re.fullmatch(
                "[A-Za-z0-9_.-]{1,20}", label
            ):
                raise ValueError("Invalid neighbor label or item ID")
        if row["item_id"] in seen:
            raise ValueError("Duplicate item_id")
        seen.add(row["item_id"])

    env = Path(sys.prefix)
    reader = Path(__file__).resolve().with_name("reader.pl")
    with TemporaryDirectory() as tmp:
        result = subprocess.run(
            [env / "bin/perl", "-I", env / "opt/evolution/EST/lib", reader],
            input=json.dumps({"records": records}),
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(result.stderr[-500:] or "EFI-GNT reader failed")
        output = json.loads(result.stdout)
    if [row["item_id"] for row in output["records"]] != [
        row["item_id"] for row in records
    ]:
        raise RuntimeError("Incomplete or reordered EFI-GNT response")
    return output


def call(records: list[Record], timeout: int = 30) -> dict:
    try:
        return {"ok": True, "tool": "efi_gnt", "result": run(records, timeout)}
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "tool": "efi_gnt", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "efi_gnt", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
