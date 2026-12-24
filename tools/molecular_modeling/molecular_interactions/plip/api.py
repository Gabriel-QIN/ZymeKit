"""Read aggregate PLIP XML counts for one existing PDB model."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from xml.etree import ElementTree


def _pdb_model(pdb: str, model: int) -> None:
    """PLIP can echo a requested model number even if the file lacks that model."""
    if (
        not isinstance(pdb, str)
        or not 0 < len(pdb) <= 120_000
        or not pdb.isascii()
        or "\0" in pdb
    ):
        raise ValueError("Provide at most 120000 ASCII characters of inline PDB text.")
    if type(model) is not int or not 1 <= model <= 9999:
        raise ValueError("model must be an integer between 1 and 9999.")
    explicit = False
    current = None
    counts = {}
    for line in pdb.splitlines():
        if line.startswith("MODEL "):
            number = line[6:].strip()
            if (
                current is not None
                or not number.isdecimal()
                or (counts and not explicit)
            ):
                raise ValueError("Expected distinct MODEL and ENDMDL blocks.")
            explicit = True
            current = int(number)
            if current in counts or not 1 <= current <= 9999:
                raise ValueError("Invalid or repeated model number.")
            counts[current] = 0
        elif line.startswith(("ATOM  ", "HETATM")):
            if explicit and current is None:
                raise ValueError("Atom outside a MODEL block.")
            if len(line) < 54:
                raise ValueError("Truncated PDB atom record.")
            try:
                finite = all(
                    math.isfinite(float(line[i : i + 8])) for i in (30, 38, 46)
                )
            except ValueError:
                finite = False
            if not finite:
                raise ValueError("PDB atom coordinates must be finite.")
            serial = current if explicit else 1
            counts[serial] = counts.get(serial, 0) + 1
        elif line.startswith("ENDMDL"):
            if current is None:
                raise ValueError("Missing MODEL before ENDMDL.")
            current = None
    if current is not None or not counts.get(model) or not all(counts.values()):
        raise ValueError("Requested PDB model is absent, incomplete or empty.")


def run(pdb: str, timeout: int = 60, model: int = 1, max_threads: int = 1) -> dict:
    """Run PLIP locally and retain only report metadata and totals."""
    _pdb_model(pdb, model)
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be 1 to 600 seconds.")
    if type(max_threads) is not int or not 1 <= max_threads <= 8:
        raise ValueError("max_threads must be an integer from 1 to 8.")
    exe = shutil.which("plip")
    if not exe:
        raise FileNotFoundError("PLIP is unavailable on PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "input.pdb").write_text(
            "\n".join(pdb.splitlines()) + "\n", encoding="ascii"
        )
        proc = subprocess.run(
            [
                exe,
                "-f",
                "input.pdb",
                "-x",
                "-O",
                "--model",
                str(model),
                "--maxthreads",
                str(max_threads),
            ],
            cwd=tmp,
            timeout=timeout,
            capture_output=True,
            check=False,
        )
    if proc.returncode:
        raise RuntimeError(f"PLIP rejected the PDB file (exit {proc.returncode}).")
    try:
        report = ElementTree.fromstring(proc.stdout)
    except ElementTree.ParseError as exc:
        raise RuntimeError("PLIP did not produce a complete XML report.") from exc
    version = report.findtext("plipversion")
    selected = report.findtext("model")
    if report.tag != "report" or not version or selected != str(model):
        raise RuntimeError("Missing PLIP report metadata or unexpected model number.")
    return {
        "version": version,
        "model": selected,
        "binding_sites": len(report.findall("bindingsite")),
        "interaction_count": len(report.findall("bindingsite/interactions/*/*")),
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "plip", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "plip", "error": "PLIP timed out."}
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "plip", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "plip", "error": "Could not execute PLIP."}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError):
            response = {
                "ok": False,
                "tool": "plip",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
