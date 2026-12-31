"""Rosetta FastRelax, cartesian_ddg mutation stability, and optional RosettaMatch wrapper."""

from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

TOOL_NAME = "rosetta_ddg"
DEFAULT_ROSETTA_ROOT = os.environ.get("ROSETTA_DDG_HOME") or os.environ.get("ROSETTA_HOME", "")
VALID_OPERATIONS = ("relax", "ddg", "relax_and_ddg", "match")
_AA3_TO_1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
    "MSE": "M", "HSD": "H", "HSE": "H", "HSP": "H",
}
_VALID_AA = set("ACDEFGHIKLMNPQRSTVWY")
_MUT_RE = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY])(\d+)([ACDEFGHIKLMNPQRSTVWY])$")
# Standard Rosetta 2016/ref2015_cart scaling (Park et al., JCTC 2016)
_REF2015_CART_SCALE = 1.0 / 2.94


def _resolve_rosetta(rosetta_home: str | None = None) -> tuple[Path, Path]:
    root = Path(rosetta_home or DEFAULT_ROSETTA_ROOT)
    bin_dir = root / "main" / "source" / "bin"
    db_dir = root / "main" / "database"
    if not bin_dir.is_dir():
        raise FileNotFoundError(
            f"Rosetta bin directory not found: {bin_dir}. Set ROSETTA_HOME or rosetta_home."
        )
    if not db_dir.is_dir():
        raise FileNotFoundError(
            f"Rosetta database directory not found: {db_dir}. Set ROSETTA_HOME or rosetta_home."
        )
    return bin_dir, db_dir


def _find_binary(bin_dir: Path, stems: tuple[str, ...]) -> str:
    for stem in stems:
        candidate = bin_dir / stem
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise FileNotFoundError(
        f"None of the Rosetta binaries {stems} were found in {bin_dir}."
    )


def _parse_pdb_residues(pdb_path: Path) -> list[dict]:
    """Extract ordered protein residues from ATOM records with 1-indexed Rosetta pose index."""
    residues: list[dict] = []
    seen: set[tuple[str, int, str]] = set()
    for line in pdb_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("ATOM  "):
            continue
        resname = line[17:20].strip().upper()
        if resname not in _AA3_TO_1:
            continue
        chain = (line[21:22] or " ").strip() or "A"
        resseq_str = line[22:26].strip()
        icode = line[26:27].strip()
        if not resseq_str:
            continue
        try:
            resseq = int(resseq_str)
        except ValueError:
            continue
        key = (chain, resseq, icode)
        if key in seen:
            continue
        seen.add(key)
        residues.append(
            {
                "pose_index": len(residues) + 1,
                "chain": chain,
                "resseq": resseq,
                "icode": icode,
                "resname": resname,
                "aa": _AA3_TO_1[resname],
            }
        )
    if not residues:
        raise ValueError(f"No standard protein ATOM residues found in {pdb_path}.")
    return residues


def _normalize_mutation(spec: str | dict, default_chain: str, residues: list[dict]) -> dict:
    """Resolve a mutation string (e.g. 'M1A' or 'A:M1A') or dict to Rosetta pose index."""
    by_chain_resseq = {(r["chain"], r["resseq"]): r for r in residues}
    by_pose = {r["pose_index"]: r for r in residues}

    if isinstance(spec, str):
        raw = spec.strip().upper()
        chain = default_chain.strip() or "A"
        if ":" in raw:
            chain_part, raw = raw.split(":", 1)
            chain = chain_part.strip() or chain
        match = _MUT_RE.fullmatch(raw)
        if not match:
            raise ValueError(
                f"Invalid mutation '{spec}'. Expected WT<pos>MUT (e.g. 'M1A' or 'A:M1A')."
            )
        wt, pos_str, mut = match.groups()
        pos = int(pos_str)
        use_pose = False
    elif isinstance(spec, dict):
        chain = str(spec.get("chain") or default_chain or "A").strip()
        wt = str(spec.get("wt") or "").strip().upper()
        mut = str(spec.get("mut") or "").strip().upper()
        if mut not in _VALID_AA:
            raise ValueError(f"Invalid mutant amino acid '{mut}'.")
        if "pose_index" in spec and spec["pose_index"] is not None:
            pos = int(spec["pose_index"])
            use_pose = True
        elif "resseq" in spec and spec["resseq"] is not None:
            pos = int(spec["resseq"])
            use_pose = False
        else:
            raise ValueError("Mutation dict must specify 'resseq' or 'pose_index'.")
    else:
        raise ValueError(f"Unsupported mutation specification: {spec!r}")

    rec = by_pose.get(pos) if use_pose else by_chain_resseq.get((chain, pos))
    if rec is None:
        raise ValueError(
            f"Mutation target not found in PDB: chain={chain} pos={pos} "
            f"(available pose indices 1..{len(residues)})."
        )
    if wt and wt != rec["aa"]:
        raise ValueError(
            f"Wild-type mismatch at chain {rec['chain']} residue {rec['resseq']} "
            f"(pose {rec['pose_index']}): expected {wt}, found {rec['aa']}."
        )
    return {
        "label": f"{rec['chain']}:{rec['aa']}{rec['resseq']}{mut}",
        "chain": rec["chain"],
        "resseq": rec["resseq"],
        "pose_index": rec["pose_index"],
        "wt": rec["aa"],
        "mut": mut,
    }


def _parse_scorefile(score_path: Path) -> float | None:
    if not score_path.is_file():
        return None
    header: list[str] | None = None
    best: float | None = None
    for line in score_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("SCORE:"):
            continue
        parts = line.split()[1:]
        if not parts:
            continue
        if "total_score" in parts:
            header = parts
            continue
        if header and "total_score" in header:
            idx = header.index("total_score")
            if idx < len(parts):
                try:
                    val = float(parts[idx])
                except ValueError:
                    continue
                if best is None or val < best:
                    best = val
    return round(best, 4) if best is not None else None


def _parse_ddg_file(ddg_path: Path) -> dict:
    """Parse Rosetta cartesian_ddg output file (.ddg)."""
    wt_scores: list[float] = []
    mut_scores: list[float] = []
    for line in ddg_path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[0] != "COMPLEX:":
            continue
        tag = parts[2].rstrip(":")
        try:
            energy = float(parts[3])
        except ValueError:
            continue
        if tag == "WT":
            wt_scores.append(energy)
        elif tag.startswith("MUT"):
            mut_scores.append(energy)
    if not wt_scores or not mut_scores:
        raise RuntimeError(
            f"Could not parse WT/MUT energies from cartesian_ddg file: {ddg_path}"
        )
    wt_mean = float(statistics.fmean(wt_scores))
    mut_mean = float(statistics.fmean(mut_scores))
    ddg_reu = mut_mean - wt_mean
    return {
        "wt_energy_reu": round(wt_mean, 4),
        "mut_energy_reu": round(mut_mean, 4),
        "ddg_reu": round(ddg_reu, 4),
        "ddg_kcal_mol_est": round(ddg_reu * _REF2015_CART_SCALE, 4),
        "n_wt_rounds": len(wt_scores),
        "n_mut_rounds": len(mut_scores),
        "wt_scores_reu": [round(v, 4) for v in wt_scores],
        "mut_scores_reu": [round(v, 4) for v in mut_scores],
    }


def _run_relax(
    pdb_path: Path,
    out_dir: Path,
    bin_dir: Path,
    db_dir: Path,
    nstruct: int,
    cartesian: bool,
    scorefxn: str,
    relax_repeats: int,
    timeout: int,
) -> dict:
    relax_bin = _find_binary(
        bin_dir,
        ("relax.static.linuxgccrelease", "relax.default.linuxgccrelease", "relax.linuxgccrelease"),
    )
    score_file = out_dir / "relax_score.sc"
    cmd = [
        relax_bin,
        "-database", str(db_dir),
        "-s", str(pdb_path),
        "-out:path:all", str(out_dir),
        "-out:file:scorefile", str(score_file),
        "-nstruct", str(nstruct),
        "-default_max_cycles", str(max(20, relax_repeats * 40)),
        "-score:weights", scorefxn,
        "-relax:constrain_relax_to_start_coords",
        "-relax:coord_constrain_sidechains",
        "-relax:ramp_constraints", "false",
        "-ex1", "-ex2",
        "-use_input_sc",
        "-flip_HNQ",
        "-no_optH", "false",
        "-ignore_unrecognized_res",
        "-overwrite",
    ]
    if cartesian:
        cmd.extend(["-relax:cartesian", "-score:weights", "ref2015_cart" if scorefxn == "ref2015" else scorefxn])
    proc = subprocess.run(
        cmd, capture_output=True, text=True, cwd=out_dir, timeout=timeout, check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Rosetta FastRelax failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )
    stem = pdb_path.stem
    pdbs = sorted(out_dir.glob(f"{stem}_*.pdb"))
    if not pdbs:
        pdbs = sorted(p for p in out_dir.glob("*.pdb") if p.resolve() != pdb_path.resolve())
    if not pdbs:
        raise RuntimeError(f"Rosetta FastRelax produced no output PDB in {out_dir}.")
    return {
        "relaxed_pdb": str(pdbs[0]),
        "relaxed_pdbs": [str(p) for p in pdbs],
        "score_file": str(score_file) if score_file.is_file() else None,
        "total_score_reu": _parse_scorefile(score_file),
        "binary": relax_bin,
    }


def _run_cartesian_ddg(
    pdb_path: Path,
    mutations: list[dict],
    out_dir: Path,
    bin_dir: Path,
    db_dir: Path,
    iterations: int,
    bbnbrs: int,
    scorefxn: str,
    timeout: int,
) -> tuple[list[dict], str]:
    ddg_bin = _find_binary(
        bin_dir,
        (
            "cartesian_ddg.static.linuxgccrelease",
            "cartesian_ddg.default.linuxgccrelease",
            "cartesian_ddg.linuxgccrelease",
        ),
    )
    cart_weights = scorefxn if "cart" in scorefxn else "ref2015_cart"
    results: list[dict] = []
    for idx, mut in enumerate(mutations):
        mut_dir = out_dir / f"mut_{idx:03d}_{mut['wt']}{mut['pose_index']}{mut['mut']}"
        mut_dir.mkdir(parents=True, exist_ok=True)
        mut_file = mut_dir / "mutation.mut"
        mut_file.write_text(
            f"total 1\n1\n{mut['wt']} {mut['pose_index']} {mut['mut']}\n",
            encoding="utf-8",
        )
        cmd = [
            ddg_bin,
            "-database", str(db_dir),
            "-s", str(pdb_path),
            "-ddg:mut_file", str(mut_file),
            "-ddg:iterations", str(iterations),
            "-ddg:cartesian",
            "-ddg:dump_pdbs", "false",
            "-ddg:bbnbrs", str(bbnbrs),
            "-score:weights", cart_weights,
            "-fa_max_dis", "9.0",
            "-ddg:legacy", "true",
            "-ignore_unrecognized_res",
            "-ex1", "-ex2",
            "-use_input_sc",
            "-flip_HNQ",
            "-no_optH", "false",
            "-overwrite",
        ]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, cwd=mut_dir, timeout=timeout, check=False
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Rosetta cartesian_ddg failed for {mut['label']} (exit {proc.returncode}): "
                f"{(proc.stderr or proc.stdout)[-1500:]}"
            )
        ddg_files = sorted(mut_dir.glob("*.ddg"))
        if not ddg_files:
            raise RuntimeError(
                f"Rosetta cartesian_ddg did not produce a .ddg file for {mut['label']} in {mut_dir}."
            )
        parsed = _parse_ddg_file(ddg_files[0])
        entry = dict(mut)
        entry.update(parsed)
        entry["ddg_file"] = str(ddg_files[0])
        results.append(entry)
    return results, ddg_bin


def _run_match(
    pdb_path: Path,
    cstfile: str | None,
    params_files: list[str] | None,
    out_dir: Path,
    bin_dir: Path,
    db_dir: Path,
    extra_flags: list[str] | None,
    timeout: int,
) -> dict:
    match_bin = _find_binary(
        bin_dir,
        ("match.static.linuxgccrelease", "match.default.linuxgccrelease", "match.linuxgccrelease"),
    )
    if not cstfile or not Path(cstfile).is_file():
        raise ValueError("operation='match' requires an existing cstfile path.")
    cmd = [
        match_bin,
        "-database", str(db_dir),
        "-s", str(pdb_path),
        "-match:geometric_constraint_file", str(Path(cstfile).resolve()),
        "-out:path:all", str(out_dir),
        "-ignore_unrecognized_res",
        "-overwrite",
    ]
    for pf in params_files or []:
        p = Path(pf).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"params file not found: {p}")
        cmd.extend(["-extra_res_fa", str(p)])
    for flag in extra_flags or []:
        if not isinstance(flag, str) or "\x00" in flag:
            raise ValueError("extra_flags entries must be clean strings.")
        cmd.append(flag)
    proc = subprocess.run(
        cmd, capture_output=True, text=True, cwd=out_dir, timeout=timeout, check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"RosettaMatch failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )
    matched_pdbs = sorted(str(p) for p in out_dir.glob("*.pdb"))
    return {
        "tool": TOOL_NAME,
        "model": "RosettaMatch",
        "backend": match_bin,
        "operation": "match",
        "inference_executed": True,
        "output_dir": str(out_dir),
        "matched_pdbs": matched_pdbs,
        "match_count": len(matched_pdbs),
    }


def run(
    pdb_path: str,
    operation: str = "relax_and_ddg",
    mutations: list[str | dict] | None = None,
    chain: str = "A",
    nstruct: int = 1,
    iterations: int = 1,
    bbnbrs: int = 1,
    cartesian_relax: bool = True,
    scorefxn: str = "ref2015_cart",
    relax_repeats: int = 1,
    cstfile: str | None = None,
    params_files: list[str] | None = None,
    extra_flags: list[str] | None = None,
    rosetta_home: str | None = None,
    output_dir: str | None = None,
    timeout: int = 1800,
) -> dict:
    """Run Rosetta FastRelax, cartesian_ddg, relax_and_ddg, or optional RosettaMatch."""
    if operation not in VALID_OPERATIONS:
        raise ValueError(f"operation must be one of {VALID_OPERATIONS}.")
    if not pdb_path or not isinstance(pdb_path, str):
        raise ValueError("pdb_path is required.")
    src_pdb = Path(pdb_path).expanduser().resolve()
    if not src_pdb.is_file():
        raise FileNotFoundError(f"pdb_path not found: {src_pdb}")
    if type(nstruct) is not int or not 1 <= nstruct <= 20:
        raise ValueError("nstruct must be an integer between 1 and 20.")
    if type(iterations) is not int or not 1 <= iterations <= 10:
        raise ValueError("iterations must be an integer between 1 and 10.")
    if type(bbnbrs) is not int or not 0 <= bbnbrs <= 5:
        raise ValueError("bbnbrs must be an integer between 0 and 5.")
    if type(relax_repeats) is not int or not 1 <= relax_repeats <= 5:
        raise ValueError("relax_repeats must be an integer between 1 and 5.")
    if type(cartesian_relax) is not bool:
        raise ValueError("cartesian_relax must be boolean.")
    if type(timeout) is not int or not 10 <= timeout <= 14400:
        raise ValueError("timeout must be an integer between 10 and 14400 seconds.")

    bin_dir, db_dir = _resolve_rosetta(rosetta_home)

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="rosetta_ddg_"))

    if operation == "match":
        return _run_match(
            src_pdb, cstfile, params_files, out_path, bin_dir, db_dir, extra_flags, timeout
        )

    residues = _parse_pdb_residues(src_pdb)
    resolved_muts: list[dict] = []
    if operation in ("ddg", "relax_and_ddg"):
        if not mutations or not isinstance(mutations, list):
            raise ValueError(f"operation='{operation}' requires a non-empty mutations list.")
        resolved_muts = [_normalize_mutation(m, chain, residues) for m in mutations]

    relax_info = None
    ddg_pdb = src_pdb
    if operation in ("relax", "relax_and_ddg"):
        relax_dir = out_path / "relax"
        relax_dir.mkdir(parents=True, exist_ok=True)
        relax_info = _run_relax(
            src_pdb,
            relax_dir,
            bin_dir,
            db_dir,
            nstruct=nstruct,
            cartesian=cartesian_relax,
            scorefxn=scorefxn,
            relax_repeats=relax_repeats,
            timeout=timeout,
        )
        ddg_pdb = Path(relax_info["relaxed_pdb"])

    ddg_results: list[dict] = []
    ddg_bin = None
    if operation in ("ddg", "relax_and_ddg"):
        ddg_dir = out_path / "ddg"
        ddg_dir.mkdir(parents=True, exist_ok=True)
        ddg_results, ddg_bin = _run_cartesian_ddg(
            ddg_pdb,
            resolved_muts,
            ddg_dir,
            bin_dir,
            db_dir,
            iterations=iterations,
            bbnbrs=bbnbrs,
            scorefxn=scorefxn,
            timeout=timeout,
        )

    return {
        "tool": TOOL_NAME,
        "model": "Rosetta 3.14 (release-371)",
        "backend": ddg_bin or (relax_info["binary"] if relax_info else str(bin_dir)),
        "operation": operation,
        "inference_executed": True,
        "input_pdb": str(src_pdb),
        "residue_count": len(residues),
        "scorefxn": scorefxn,
        "output_dir": str(out_path),
        "relax": relax_info,
        "mutations": ddg_results,
        "ddg_scale_factor": round(_REF2015_CART_SCALE, 6),
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": TOOL_NAME, "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": TOOL_NAME, "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": TOOL_NAME, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
