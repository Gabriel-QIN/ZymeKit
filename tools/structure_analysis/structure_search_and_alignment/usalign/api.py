"""Compare a selected pair of monomer chains with US-align."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def _prepare(
    folder: Path, index: int, text: str, chain: str | None, model: int | None
) -> tuple[str, list[str]]:
    """Choose the native input format and selectors for one side of the comparison."""
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 120000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"Input {index} must contain 1 to 120000 ASCII characters")
    mmcif = bool(re.search(r"(?im)^data_\S+", text) and "_atom_site." in text.lower())
    if not mmcif:
        records = [r for r in text.splitlines() if r.startswith("ATOM  ")]
        if not records:
            raise ValueError(f"Missing ATOM records for input {index}")
        for line in records:
            if len(line) < 54 or not all(
                math.isfinite(float(line[i : i + 8])) for i in (30, 38, 46)
            ):
                raise ValueError(f"Invalid PDB coordinates for input {index}")
    flags = [f"-infmt{index}", "3" if mmcif else "0"]
    if chain is not None:
        if not isinstance(chain, str) or not re.fullmatch(r"[a-zA-Z0-9_]{1,16}", chain):
            raise ValueError(
                f"Expected one alphanumeric chain ID or _ for input {index}"
            )
        if not mmcif and len(chain) != 1:
            raise ValueError("PDB chain identifiers occupy one character")
        flags.extend([f"-chain{index}", chain])
    if model is not None:
        if type(model) is not int or not 1 <= model <= 9999:
            raise ValueError(f"Expected model 1 to 9999 for input {index}")
        flags.extend([f"-model{index}", str(model)])
    filename = f"input{index}." + ("cif" if mmcif else "pdb")
    (folder / filename).write_text(text, encoding="ascii")
    return filename, flags


def parse_usalign(report: str) -> dict:
    """Require one monomer alignment with one normalized score per input."""
    sizes = re.findall(
        r"^Length of Structure_([12]):\s*(\d+) residues", report, re.MULTILINE
    )
    values = re.findall(
        r"^TM-score=\s*(\d+\.\d+)\s+\((?:if )?normalized by length of Structure_([12])\b",
        report,
        re.MULTILINE,
    )
    aligned = re.findall(
        r"^Aligned length=\s*(\d+), RMSD=\s*(\d+\.\d+), Seq_ID=n_identical/n_aligned=\s*(\d+\.\d+)",
        report,
        re.MULTILINE,
    )
    # US-align may exit with code 0 even if a selected chain cannot be parsed.
    if (
        [index for index, _ in sizes] != ["1", "2"]
        or [index for _, index in values] != ["1", "2"]
        or len(aligned) != 1
    ):
        raise RuntimeError(
            "No complete pair of US-align results. Check chain and model identifiers."
        )
    lengths = [int(n) for _, n in sizes]
    scores = [float(n) for n, _ in values]
    count, rmsd_text, fraction = aligned[0]
    pairs = int(count)
    rmsd, identity = float(rmsd_text), float(fraction)
    if (
        not 0 < pairs <= min(lengths)
        or not math.isfinite(rmsd)
        or not all(0 <= value <= 1 for value in [identity, *scores])
    ):
        raise RuntimeError("Inconsistent US-align counts, distances or fractions")
    return {
        "report": report,
        "tm_scores": scores,
        "chain_lengths": lengths,
        "aligned_length": pairs,
        "rmsd_angstrom": rmsd,
        "identity_fraction": identity,
    }


def run(
    first: str,
    second: str,
    timeout: int = 60,
    chain1: str | None = None,
    chain2: str | None = None,
    model1: int | None = None,
    model2: int | None = None,
    molecule: str = "auto",
    fast: bool = False,
) -> dict:
    """Run one local monomer comparison with explicit chain and model choices."""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds")
    if type(fast) is not bool:
        raise TypeError("fast must be boolean")
    if molecule not in ("auto", "prot", "RNA"):
        raise ValueError("molecule must be auto, prot or RNA")
    binary = shutil.which("USalign")
    if not binary:
        raise FileNotFoundError("USalign is missing from PATH")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        left, left_options = _prepare(folder, 1, first, chain1, model1)
        right, right_options = _prepare(folder, 2, second, chain2, model2)
        command = [
            binary,
            left,
            right,
            "-mm",
            "0",
            "-ter",
            "2",
            "-mol",
            molecule,
            *left_options,
            *right_options,
        ]
        if fast:
            command.append("-fast")
        proc = subprocess.run(
            command,
            cwd=folder,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    if proc.returncode:
        raise RuntimeError(
            proc.stderr[-500:] or f"US-align exited with code {proc.returncode}"
        )
    result = parse_usalign(proc.stdout)
    result["warnings"] = proc.stderr.splitlines()
    return result


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "usalign", "result": run(*args, **kwargs)}
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.TimeoutExpired,
    ) as exc:
        return {"ok": False, "tool": "usalign", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        response = {"ok": False, "tool": "usalign", "error": "Expected a JSON object"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
