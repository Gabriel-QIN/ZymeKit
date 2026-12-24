"""Pairwise DaliLite v5 summaries from two single-chain PDB records."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(first: str, second: str, oneway: bool = False, timeout: int = 60) -> dict:
    """Compare two individual chains with DaliLite's serial alignment routine."""
    if type(oneway) != bool or type(timeout) != int or not 1 <= timeout <= 300:
        raise ValueError("Invalid direction or timeout")
    script = shutil.which("dali.pl")
    if not script:
        raise FileNotFoundError("Add the DaliLite v5 bin directory to PATH")
    script = Path(script).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i, text in enumerate([first, second], 1):
            if len(text) > 120000 or not text.isascii() or "\x00" in text:
                raise ValueError("Invalid PDB size or encoding")
            chains = {
                line[21:22] for line in text.splitlines() if line.startswith("ATOM  ")
            }
            if len(chains) != 1 or not next(iter(chains)).isalnum():
                raise ValueError(
                    "Expected one named alphanumeric protein chain per PDB"
                )
            (root / f"dat{i}").mkdir()
            (root / f"input{i}.pdb").write_text(text)
        cmd = [
            "perl",
            str(script),
            "--pdbfile1",
            "input1.pdb",
            "--pdbfile2",
            "input2.pdb",
            "--pdbid1",
            "qury",
            "--pdbid2",
            "targ",
            "--dat1",
            "dat1",
            "--dat2",
            "dat2",
            "--outfmt",
            "summary",
            "--np",
            "1",
            "--clean",
        ]
        if oneway:
            cmd.append("--oneway")
        env = os.environ.copy()
        env.setdefault("DALI_CONF", str(script.with_name("dali.conf")))
        proc = subprocess.run(
            cmd,
            cwd=root,
            env=env,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr[-1000:] or proc.stdout[-1000:] or "DaliLite failed"
            )
        reports = list(root.glob("qury?.txt"))
        if len(reports) != 1:
            raise RuntimeError("Missing or ambiguous DALI query summary")
        summary = reports[0].read_text().split("# Structural equivalences", 1)[0]
        match = re.search(
            r"^\s*\d+:\s+targ-(\w)\s+(-?[\d.]+)\s+([\d.]+)\s+(\d+)\s+(\d+)\s+([\d.]+)",
            summary,
            re.MULTILINE,
        )
        if not match:
            raise RuntimeError("DaliLite returned no readable summary match")
        chain, z, rmsd, aligned, length, identity = match.groups()
        if not 0 < int(aligned) <= int(length) or not 0 <= float(identity) <= 100:
            raise RuntimeError("Inconsistent DaliLite summary")
        return {
            "target_chain": chain,
            "z_score": float(z),
            "rmsd_angstrom": float(rmsd),
            "aligned_length": int(aligned),
            "target_length": int(length),
            "identity_percent": float(identity),
        }


def call(first: str, second: str, oneway: bool = False, timeout: int = 60) -> dict:
    try:
        return {
            "ok": True,
            "tool": "dali",
            "result": run(first, second, oneway, timeout),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "dali", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "dali", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
