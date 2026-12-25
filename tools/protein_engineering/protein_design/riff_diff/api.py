"""Standalone Riff-Diff catalytic motif library and scaffold contig generator."""

from __future__ import annotations

import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_ID = "riff_diff"
TOOL_DIR = Path(__file__).resolve().parent
_RESID_RE = re.compile(r"^[A-Za-z][1-9][0-9]*$")


def _resolve_riff_diff_root() -> Path:
    """Resolve the Riff-Diff codebase directory from RIFF_DIFF_DATA."""
    root = os.environ.get("RIFF_DIFF_DATA")
    if not root:
        raise RuntimeError(
            "Set RIFF_DIFF_DATA to the Riff-Diff directory containing "
            "create_fragment_library.py and database/."
        )
    base = Path(root).expanduser().resolve()
    script = base / "create_fragment_library.py"
    db = base / "database" / "bb_dep_rotlibs"
    if not script.is_file():
        raise FileNotFoundError(f"Missing Riff-Diff script: {script}")
    if not db.is_dir():
        raise FileNotFoundError(f"Missing Riff-Diff rotamer database: {db}")
    return base


def _resolve_pdb_source(
    theozyme_pdb_path: str | None,
    theozyme_pdb_text: str | None,
) -> tuple[str, str]:
    """Return (pdb_text, source_label) from either a path or inline PDB text."""
    if theozyme_pdb_text is not None:
        if not isinstance(theozyme_pdb_text, str) or not theozyme_pdb_text.strip():
            raise ValueError("theozyme_pdb_text must be a non-empty PDB string.")
        if "\x00" in theozyme_pdb_text or len(theozyme_pdb_text) > 10_000_000:
            raise ValueError("Invalid theozyme_pdb_text payload.")
        return theozyme_pdb_text, "inline_pdb_text"
    if theozyme_pdb_path is not None:
        if not isinstance(theozyme_pdb_path, str) or not theozyme_pdb_path.strip():
            raise ValueError("theozyme_pdb_path must be a non-empty file path.")
        cand = Path(theozyme_pdb_path).expanduser()
        if not cand.is_file() and not cand.is_absolute():
            rel = TOOL_DIR / cand
            if rel.is_file():
                cand = rel
        if not cand.is_file():
            raise FileNotFoundError(f"Theozyme PDB file not found: {theozyme_pdb_path}")
        return cand.resolve().read_text(encoding="utf-8"), cand.name
    raise ValueError("Provide either theozyme_pdb_path or theozyme_pdb_text.")


def _validate_id_list(values: list[str], label: str, min_len: int = 1) -> list[str]:
    if not isinstance(values, list) or len(values) < min_len:
        raise ValueError(f"{label} must be a list with at least {min_len} entries.")
    if len(values) > 12:
        raise ValueError(f"{label} exceeds maximum of 12 entries.")
    cleaned: list[str] = []
    for raw in values:
        if not isinstance(raw, str) or not _RESID_RE.fullmatch(raw.strip()):
            raise ValueError(
                f"Invalid residue identifier {raw!r} in {label}; expected e.g. 'A1083'."
            )
        cleaned.append(raw.strip())
    if len(set(cleaned)) != len(cleaned):
        raise ValueError(f"Duplicate entries found in {label}.")
    return cleaned


def _write_protflow_config(cfg_path: Path) -> None:
    """Create a standalone ProtFlow config.py pointing to the active Python env."""
    import protflow

    pkg_dir = Path(protflow.__file__).resolve().parent
    aux_dir = pkg_dir / "tools" / "runners_auxiliary_scripts"
    py_dir = str(Path(sys.executable).resolve().parent) + os.sep
    cfg_path.write_text(
        f"PROTFLOW_DIR = {str(pkg_dir)!r}\n"
        f"PROTFLOW_ENV = {py_dir!r}\n"
        f"AUXILIARY_RUNNER_SCRIPTS_DIR = {str(aux_dir)!r}\n"
        "ROSETTA_BIN_PATH = ''\n",
        encoding="utf-8",
    )


def _format_rfdiffusion_contigs(
    motif_contigs: str,
    frag_length: str,
    total_length: int,
    flanker_length: int,
    flanking: str,
    channel_contig: str | None,
    motif_residues: dict,
    fixed_residues: dict,
) -> tuple[str, str]:
    """Generate RFdiffusion contigmap.contigs and contigmap.inpaint_seq strings."""
    frags = [f for f in motif_contigs.split(",") if f]
    frag_total = sum(int(s) for s in str(frag_length).split(",") if s)
    num_linkers = len(frags) - 1
    if num_linkers > 0:
        linker_max = max(10, 5 + int((total_length - flanker_length - frag_total) / num_linkers))
        joined = f"/10-{linker_max}/".join(frags)
    else:
        joined = frags[0] if frags else ""
    if flanking == "split":
        contig = f"{flanker_length}/{joined}/{flanker_length}"
    elif flanking == "cterm":
        contig = f"{joined}/{flanker_length}"
    elif flanking == "nterm":
        contig = f"{flanker_length}/{joined}"
    else:
        raise ValueError("flanking must be 'split', 'nterm', or 'cterm'.")
    if channel_contig:
        contig = f"{channel_contig}/0 {contig}"

    fixed_set = {(ch, int(pos)) for ch, pos in fixed_residues.get("residues", [])}
    inpaint_parts = [
        f"{ch}{int(pos)}"
        for ch, pos in motif_residues.get("residues", [])
        if (ch, int(pos)) not in fixed_set
    ]
    return f"contigmap.contigs=[{contig}]", f"contigmap.inpaint_seq=[{'/'.join(inpaint_parts)}]"


def run(
    theozyme_resnums: list[str],
    ligands: list[str],
    theozyme_pdb_path: str | None = None,
    theozyme_pdb_text: str | None = None,
    covalent_bonds: dict[str, str] | None = None,
    add_equivalent_func_groups: bool = False,
    rotamer_positions: str | list[int] = "auto",
    max_frags_per_residue: int = 8,
    max_top_out: int = 10,
    max_paths_per_ensemble: int = 1,
    rmsd_cutoff: float = 0.5,
    prob_cutoff: float = 0.05,
    rot_lig_clash_vdw_multiplier: float = 0.7,
    total_length: int = 150,
    flanker_length: int = 20,
    flanking: str = "split",
    cpus: int = 4,
) -> dict:
    """Build a Riff-Diff catalytic motif library and RFdiffusion scaffold contigs.

    Args:
        theozyme_resnums: Active-site residue IDs with chain prefix (e.g. ``["A1083", "A1051"]``).
        ligands: Ligand residue IDs with chain prefix (e.g. ``["A5001"]``).
        theozyme_pdb_path: Path to the input theozyme PDB file.
        theozyme_pdb_text: Inline PDB content (alternative to ``theozyme_pdb_path``).
        covalent_bonds: Optional per-residue covalent bond map (e.g. ``{"A1083": "NZ:A5001-C13"}``).
        add_equivalent_func_groups: Include functionally equivalent sidechains (ASP/GLU, ASN/GLN, VAL/ILE).
        rotamer_positions: ``"auto"`` or list of 1-based positions on the 7-residue helical fragment.
        max_frags_per_residue: Maximum non-clashing fragments kept per catalytic residue (1-50).
        max_top_out: Maximum top-ranked motif paths to return (1-50).
        max_paths_per_ensemble: Maximum chain permutations kept per ensemble (1-24).
        rmsd_cutoff: Minimum heavy-atom RMSD (Angstrom) between retained fragments.
        prob_cutoff: Minimum Dunbrack rotamer probability threshold.
        rot_lig_clash_vdw_multiplier: Van der Waals clash multiplier between sidechain and ligand.
        total_length: Target scaffold length (residues) for RFdiffusion contig generation.
        flanker_length: Terminal flanking length (residues) for RFdiffusion contig generation.
        flanking: Flanking placement: ``"split"``, ``"nterm"``, or ``"cterm"``.
        cpus: Number of local worker processes for pairwise clash filtering (1-16).

    Returns:
        Dictionary with ranked catalytic motif assemblies, PDB structures, and RFdiffusion contigs.
    """
    res_ids = _validate_id_list(theozyme_resnums, "theozyme_resnums", min_len=1)
    lig_ids = _validate_id_list(ligands, "ligands", min_len=1)
    pdb_text, pdb_source = _resolve_pdb_source(theozyme_pdb_path, theozyme_pdb_text)

    if covalent_bonds is not None:
        if not isinstance(covalent_bonds, dict):
            raise ValueError("covalent_bonds must be a mapping of residue ID to bond spec.")
        for k, v in covalent_bonds.items():
            if k not in res_ids:
                raise ValueError(f"covalent_bonds key {k!r} is not in theozyme_resnums.")
            if not isinstance(v, str) or not v.strip():
                raise ValueError(f"covalent_bonds[{k!r}] must be a non-empty string.")

    if not isinstance(add_equivalent_func_groups, bool):
        raise ValueError("add_equivalent_func_groups must be a boolean.")
    if rotamer_positions != "auto":
        if (
            not isinstance(rotamer_positions, list)
            or not rotamer_positions
            or not all(type(p) is int and 1 <= p <= 7 for p in rotamer_positions)
        ):
            raise ValueError("rotamer_positions must be 'auto' or a list of ints in 1..7.")
    if type(max_frags_per_residue) is not int or not 1 <= max_frags_per_residue <= 50:
        raise ValueError("max_frags_per_residue must be an integer in 1..50.")
    if type(max_top_out) is not int or not 1 <= max_top_out <= 50:
        raise ValueError("max_top_out must be an integer in 1..50.")
    if type(max_paths_per_ensemble) is not int or not 1 <= max_paths_per_ensemble <= 24:
        raise ValueError("max_paths_per_ensemble must be an integer in 1..24.")
    if not isinstance(rmsd_cutoff, (int, float)) or not 0.0 <= float(rmsd_cutoff) <= 5.0:
        raise ValueError("rmsd_cutoff must be between 0.0 and 5.0.")
    if not isinstance(prob_cutoff, (int, float)) or not 0.0 <= float(prob_cutoff) <= 1.0:
        raise ValueError("prob_cutoff must be between 0.0 and 1.0.")
    if not isinstance(rot_lig_clash_vdw_multiplier, (int, float)) or not 0.1 <= float(rot_lig_clash_vdw_multiplier) <= 2.0:
        raise ValueError("rot_lig_clash_vdw_multiplier must be between 0.1 and 2.0.")
    if type(total_length) is not int or not 30 <= total_length <= 600:
        raise ValueError("total_length must be an integer in 30..600.")
    if type(flanker_length) is not int or not 0 <= flanker_length <= 150:
        raise ValueError("flanker_length must be an integer in 0..150.")
    if flanking not in ("split", "nterm", "cterm"):
        raise ValueError("flanking must be 'split', 'nterm', or 'cterm'.")
    if type(cpus) is not int or not 1 <= cpus <= 16:
        raise ValueError("cpus must be an integer in 1..16.")

    riff_root = _resolve_riff_diff_root()
    script = riff_root / "create_fragment_library.py"

    with tempfile.TemporaryDirectory(prefix="riff_diff_") as tmpdir:
        tmp = Path(tmpdir)
        theozyme_file = tmp / "theozyme.pdb"
        theozyme_file.write_text(pdb_text, encoding="utf-8")

        work_dir = tmp / "outputs"
        cfg_file = tmp / "protflow_config.py"
        _write_protflow_config(cfg_file)

        in_cfg: dict = {
            "working_dir": str(work_dir),
            "theozyme_pdb": str(theozyme_file),
            "theozyme_resnums": res_ids,
            "ligands": lig_ids,
            "add_equivalent_func_groups": add_equivalent_func_groups,
            "rotamer_positions": rotamer_positions,
            "max_frags_per_residue": max_frags_per_residue,
            "max_top_out": max_top_out,
            "max_random_out": 0,
            "max_paths_per_ensemble": max_paths_per_ensemble,
            "rmsd_cutoff": float(rmsd_cutoff),
            "prob_cutoff": float(prob_cutoff),
            "rot_lig_clash_vdw_multiplier": float(rot_lig_clash_vdw_multiplier),
            "jobstarter": "Local",
            "cpus": cpus,
        }
        if covalent_bonds:
            for resid, bond in covalent_bonds.items():
                in_cfg[resid] = {"covalent_bonds": bond}

        json_file = tmp / "input.json"
        json_file.write_text(json.dumps(in_cfg, indent=2), encoding="utf-8")

        env = os.environ.copy()
        env["PROTFLOW_CONFIG"] = str(cfg_file)
        env["MPLBACKEND"] = "Agg"
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["OMP_NUM_THREADS"] = "1"

        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(script),
                "--riff_diff_dir",
                str(riff_root),
                "--input_json",
                str(json_file),
            ],
            cwd=str(tmp),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[-1500:]
            raise RuntimeError(
                f"Riff-Diff create_fragment_library.py failed (exit {proc.returncode}): {tail}"
            )

        selected_file = work_dir / "selected_paths.json"
        if not selected_file.is_file():
            raise RuntimeError("Riff-Diff completed without producing selected_paths.json.")
        table = json.loads(selected_file.read_text(encoding="utf-8"))
        indices = sorted(table.get("path_name", {}).keys(), key=lambda x: int(x))
        if not indices:
            raise RuntimeError("Riff-Diff produced zero valid motif paths.")

        top_paths: list[dict] = []
        for idx in indices[:max_top_out]:
            motif_pdb_path = Path(table["poses"][idx])
            motif_pdb_text = motif_pdb_path.read_text(encoding="utf-8") if motif_pdb_path.is_file() else ""
            motif_contigs = str(table["motif_contigs"][idx])
            frag_len = str(table["frag_length"][idx])
            ch_contig = table.get("channel_contig", {}).get(idx)
            motif_res = table["motif_residues"][idx]
            fixed_res = table["fixed_residues"][idx]
            rfd_contig, rfd_inpaint = _format_rfdiffusion_contigs(
                motif_contigs=motif_contigs,
                frag_length=frag_len,
                total_length=total_length,
                flanker_length=flanker_length,
                flanking=flanking,
                channel_contig=str(ch_contig) if ch_contig else None,
                motif_residues=motif_res,
                fixed_residues=fixed_res,
            )
            cov_val = table.get("covalent_bonds", {}).get(idx)
            top_paths.append(
                {
                    "path_name": str(table["path_name"][idx]),
                    "path_order": str(table["path_order"][idx]),
                    "chain_id": str(table["chain_id"][idx]),
                    "rotamer_pos": str(table["rotamer_pos"][idx]),
                    "frag_length": frag_len,
                    "path_score": float(table["path_score"][idx]),
                    "rotamer_probability_mean": float(table["rotamer_probability_mean"][idx]),
                    "phi_psi_occurrence_mean": float(table["phi_psi_occurrence_mean"][idx]),
                    "motif_contigs": motif_contigs,
                    "channel_contig": str(ch_contig) if ch_contig else "",
                    "rfdiffusion_contigs": rfd_contig,
                    "rfdiffusion_inpaint_seq": rfd_inpaint,
                    "covalent_bonds": str(cov_val) if cov_val else "",
                    "motif_pdb_text": motif_pdb_text,
                }
            )

        params_file = work_dir / "motif_library_assembly" / "ligand" / "LG1.params"
        params_text = params_file.read_text(encoding="utf-8") if params_file.is_file() else None

    return {
        "model": "Riff-Diff (create_fragment_library)",
        "execution_mode": "local_motif_library_and_rfdiffusion_contigs",
        "source_pdb": pdb_source,
        "theozyme_resnums": res_ids,
        "ligands": lig_ids,
        "num_selected_paths": len(indices),
        "top_paths": top_paths,
        "ligand_params_generated": params_text is not None,
        "ligand_params_text": params_text,
    }


def call(
    theozyme_resnums: list[str],
    ligands: list[str],
    theozyme_pdb_path: str | None = None,
    theozyme_pdb_text: str | None = None,
    covalent_bonds: dict[str, str] | None = None,
    add_equivalent_func_groups: bool = False,
    rotamer_positions: str | list[int] = "auto",
    max_frags_per_residue: int = 8,
    max_top_out: int = 10,
    max_paths_per_ensemble: int = 1,
    rmsd_cutoff: float = 0.5,
    prob_cutoff: float = 0.05,
    rot_lig_clash_vdw_multiplier: float = 0.7,
    total_length: int = 150,
    flanker_length: int = 20,
    flanking: str = "split",
    cpus: int = 4,
) -> dict:
    """Envelope wrapper around :func:`run` for MCP/CLI JSON dispatch."""
    try:
        result = run(
            theozyme_resnums=theozyme_resnums,
            ligands=ligands,
            theozyme_pdb_path=theozyme_pdb_path,
            theozyme_pdb_text=theozyme_pdb_text,
            covalent_bonds=covalent_bonds,
            add_equivalent_func_groups=add_equivalent_func_groups,
            rotamer_positions=rotamer_positions,
            max_frags_per_residue=max_frags_per_residue,
            max_top_out=max_top_out,
            max_paths_per_ensemble=max_paths_per_ensemble,
            rmsd_cutoff=rmsd_cutoff,
            prob_cutoff=prob_cutoff,
            rot_lig_clash_vdw_multiplier=rot_lig_clash_vdw_multiplier,
            total_length=total_length,
            flanker_length=flanker_length,
            flanking=flanking,
            cpus=cpus,
        )
        return {"ok": True, "tool": TOOL_ID, "result": result}
    except Exception as exc:
        return {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }


assert tuple(inspect.signature(call).parameters.values()) == tuple(
    inspect.signature(run).parameters.values()
)


if __name__ == "__main__":
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Input JSON must be an object.")
        response = call(**payload)
    except Exception as exc:
        response = {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
