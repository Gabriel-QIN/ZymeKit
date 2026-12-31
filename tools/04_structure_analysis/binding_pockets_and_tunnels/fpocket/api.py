"""Detect and rank protein binding pockets with fpocket on one PDB model."""

from __future__ import annotations

import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path


def _coordinates(pdb: str) -> list[str]:
    if not isinstance(pdb, str) or len(pdb) > 500000 or not pdb.isascii() or "\x00" in pdb:
        raise ValueError("Supply an ASCII PDB of at most 500000 characters.")
    lines = pdb.splitlines()
    if sum(line.startswith("MODEL ") for line in lines) > 1:
        raise ValueError("Use a single model.")
    atoms = [line for line in lines if line.startswith("ATOM  ")]
    if len(atoms) < 4:
        raise ValueError("At least four ATOM records are required.")
    for atom in atoms:
        if (
            len(atom) < 54
            or len(atom) > 100
            or not all(math.isfinite(float(atom[i : i + 8])) for i in (30, 38, 46))
        ):
            raise ValueError("Invalid PDB coordinates.")
    return atoms


def _parse_pocket_atoms(pdb_path: Path) -> tuple[list[float], list[str]]:
    coords: list[tuple[float, float, float]] = []
    residues: set[str] = set()
    for line in pdb_path.read_text(encoding="ascii", errors="ignore").splitlines():
        if not line.startswith(("ATOM  ", "HETATM")) or len(line) < 54:
            continue
        x = float(line[30:38])
        y = float(line[38:46])
        z = float(line[46:54])
        if math.isfinite(x) and math.isfinite(y) and math.isfinite(z):
            coords.append((x, y, z))
        resname = line[17:20].strip()
        chain = line[21:22].strip() or "_"
        resseq = line[22:26].strip()
        if resname and resseq:
            residues.add(f"{chain}:{resname}{resseq}")
    if coords:
        center = [
            round(statistics.fmean(c[0] for c in coords), 3),
            round(statistics.fmean(c[1] for c in coords), 3),
            round(statistics.fmean(c[2] for c in coords), 3),
        ]
    else:
        center = [0.0, 0.0, 0.0]

    def _sort_key(label: str) -> tuple[str, int, str]:
        chain, rest = label.split(":", 1)
        m = re.search(r"(-?\d+)$", rest)
        return (chain, int(m.group(1)) if m else 0, rest)

    return center, sorted(residues, key=_sort_key)


def _float_field(fields: dict[str, str], key: str) -> float | None:
    raw = fields.get(key)
    if raw is None:
        return None
    val = float(raw)
    return round(val, 4) if math.isfinite(val) else None


def run(pdb: str, min_spheres: int = 15, timeout: int = 60) -> dict:
    """Run fpocket and return ranked cavity predictions with geometry and lining residues."""
    atoms = _coordinates(pdb)
    if type(min_spheres) is not int or not 1 <= min_spheres <= 10000:
        raise ValueError("min_spheres must be an integer from 1 to 10000.")
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("timeout must be 1 to 300 seconds.")
    exe = shutil.which("fpocket")
    if not exe:
        raise FileNotFoundError("fpocket is missing from PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "structure.pdb").write_text("\n".join(atoms) + "\nEND\n", encoding="ascii")
        proc = subprocess.run(
            [exe, "-f", "structure.pdb", "-i", str(min_spheres)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        log = proc.stdout + "\n" + proc.stderr
        report = root / "structure_out" / "structure_info.txt"
        if proc.returncode or "POCKET HUNTING ENDS" not in log or not report.is_file():
            raise RuntimeError(
                f"fpocket did not produce a complete report (exit {proc.returncode})."
            )
        text = report.read_text(encoding="ascii", errors="ignore")
        parts = re.split(r"(?m)^Pocket\s+(\d+)\s*:\s*$", text)
        if parts[0].strip() or (len(parts) == 1 and "no pocket" not in log.lower()):
            raise RuntimeError("Unrecognized fpocket descriptor report.")
        pockets_dir = report.parent / "pockets"
        pockets: list[dict] = []
        sizes: list[int] = []
        volumes: list[float] = []
        for idx in range(1, len(parts), 2):
            rank = int(parts[idx])
            block = parts[idx + 1]
            fields = {
                k.strip(): v.strip()
                for k, v in (line.split(":", 1) for line in block.splitlines() if ":" in line)
            }
            count = int(fields["Number of Alpha Spheres"])
            volume = float(fields["Volume"])
            if count < min_spheres or not math.isfinite(volume) or volume < 0:
                raise RuntimeError("Invalid cavity measurements.")
            sizes.append(count)
            volumes.append(volume)
            atm_pdb = pockets_dir / f"pocket{rank}_atm.pdb"
            center, lining = _parse_pocket_atoms(atm_pdb) if atm_pdb.is_file() else ([0.0, 0.0, 0.0], [])
            pockets.append(
                {
                    "rank": rank,
                    "score": _float_field(fields, "Score"),
                    "druggability_score": _float_field(fields, "Druggability Score"),
                    "alpha_sphere_count": count,
                    "volume_a3": round(volume, 4),
                    "total_sasa_a2": _float_field(fields, "Total SASA"),
                    "hydrophobicity_score": _float_field(fields, "Hydrophobicity score"),
                    "center": center,
                    "lining_residues": lining,
                }
            )
        if len(list(pockets_dir.glob("pocket*_vert.pqr"))) != len(sizes):
            raise RuntimeError("fpocket cavity file count differs from the report.")
    return {
        "atom_count": len(atoms),
        "pocket_count": len(sizes),
        "alpha_sphere_count": sum(sizes),
        "mean_volume_a3": round(math.fsum(volumes) / len(volumes), 4) if volumes else None,
        "min_spheres": min_spheres,
        "pockets": pockets,
    }


def call(pdb: str, min_spheres: int = 15, timeout: int = 60) -> dict:
    try:
        return {"ok": True, "tool": "fpocket", "result": run(pdb, min_spheres, timeout)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "fpocket", "error": "fpocket timed out."}
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "fpocket", "error": str(exc)}
    except (KeyError, OSError):
        return {"ok": False, "tool": "fpocket", "error": "Could not read the fpocket report."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "fpocket", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
