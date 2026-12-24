"""Read a Rate4Site empirical Bayes report for an existing alignment."""

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(
    rows: list[str], model: str = "JTT", categories: int = 16, timeout: int = 60
) -> dict:
    """Return Rate4Site posterior summaries indexed by the first aligned row."""
    if (
        not isinstance(rows, list)
        or not 4 <= len(rows) <= 32
        or len(set(map(len, rows))) != 1
        or not all(
            re.fullmatch("[ACDEFGHIKLMNPQRSTVWY-]{20,240}", s) and s.strip("-")
            for s in rows
        )
        or "-" in rows[0]
        or len(set(rows)) < 2
    ):
        raise ValueError(
            "Provide 4 to 32 aligned proteins with 20 to 240 columns, variation, and an ungapped first row"
        )
    models = {"JTT": "-Mj", "WAG": "-Mw"}
    if (
        model not in models
        or type(categories) != int
        or not 4 <= categories <= 32
        or type(timeout) != int
        or not 1 <= timeout <= 300
    ):
        raise ValueError("Invalid model, rate categories or timeout")
    exe = shutil.which("rate4site")
    if not exe:
        raise FileNotFoundError("Install Rate4Site 3")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "input.fa").write_text(
            "".join(f">row{i}\n{s}\n" for i, s in enumerate(rows))
        )
        command = [
            exe,
            "-s",
            "input.fa",
            "-o",
            "rates.txt",
            models[model],
            "-ib",
            "-bn",
            "-k",
            str(categories),
        ]
        result = subprocess.run(
            command,
            cwd=tmp,
            timeout=timeout,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(
                result.stderr[-1000:] or result.stdout[-1000:] or "Rate4Site failed"
            )
        sites = []
        for line in (root / "rates.txt").read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            position, residue, score, interval, std, coverage = line.split()
            low, high = map(float, interval.strip("[]").split(","))
            present, total = map(int, coverage.split("/"))
            if (
                int(position) != len(sites) + 1
                or total != len(rows)
                or not 0 < present <= total
                or low > high
                or not all(map(math.isfinite, [low, high, float(score), float(std)]))
            ):
                raise RuntimeError("Invalid Rate4Site row")
            sites.append(
                {
                    "position": int(position),
                    "residue": residue,
                    "score": float(score),
                    "lower": low,
                    "upper": high,
                    "std": float(std),
                    "present": present,
                }
            )
        if "".join(site["residue"] for site in sites) != rows[0]:
            raise RuntimeError("Rate4Site report does not match the reference")
        return {"sites": sites}


def call(
    rows: list[str], model: str = "JTT", categories: int = 16, timeout: int = 60
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "rate4site",
            "result": run(rows, model, categories, timeout),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "rate4site", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        response = {"ok": False, "tool": "rate4site", "error": "Expected a JSON request object with aligned rows."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
