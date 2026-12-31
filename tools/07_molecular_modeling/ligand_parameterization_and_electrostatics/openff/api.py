"""Standalone OpenFF Toolkit + Interchange ligand parameterization wrapper."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import warnings
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

_TOOLKIT_DIR = Path(__file__).resolve().parent


def _ensure_env_bin_on_path() -> None:
    """Prepend the active Python bin directory to PATH so AmberTools is discoverable."""
    bin_dir = str(Path(sys.executable).resolve().parent)
    current = os.environ.get("PATH", "")
    parts = current.split(os.pathsep) if current else []
    if bin_dir not in parts:
        os.environ["PATH"] = os.pathsep.join([bin_dir, *parts]) if parts else bin_dir


def _resolve_input_path(input_path: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"Ligand input file not found: {input_path}")


def run(
    smiles: str | None = None,
    sdf: str | None = None,
    input_path: str | None = None,
    force_field: str = "openff-2.2.0.offxml",
    charge_method: str = "am1bcc",
    export_openmm_xml: bool = False,
    output_dir: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    """Parameterize a small molecule with OpenFF Sage, build Interchange, and validate an OpenMM System."""
    provided = [(k, v) for k, v in (("smiles", smiles), ("sdf", sdf), ("input_path", input_path)) if v is not None]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'smiles', 'sdf', or 'input_path'.")
    src_kind, src_val = provided[0]
    if not isinstance(src_val, str) or not src_val.strip():
        raise ValueError(f"{src_kind} must be a non-empty string.")
    if not isinstance(force_field, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+\.offxml", force_field.strip()):
        raise ValueError("force_field must be a valid .offxml filename (e.g. 'openff-2.2.0.offxml').")
    ff_name = force_field.strip()
    if charge_method not in ("am1bcc", "gasteiger"):
        raise ValueError("charge_method must be 'am1bcc' or 'gasteiger'.")
    if type(export_openmm_xml) is not bool:
        raise ValueError("export_openmm_xml must be boolean.")
    if type(timeout) is not int or not 5 <= timeout <= 600:
        raise ValueError("timeout must be an integer in [5, 600] seconds.")

    _ensure_env_bin_on_path()

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            import openff.interchange
            import openff.toolkit
            import openmm
            from openff.toolkit import ForceField, Molecule
            from openff.toolkit.typing.engines.smirnoff import get_available_force_fields
            from openff.units import unit as off_unit
            from rdkit import Chem, rdBase
            from rdkit.Chem import AllChem
        except ImportError as exc:
            raise ImportError(
                "OpenFF parameterization requires 'openff-toolkit', 'openff-interchange', 'openmm', and 'rdkit'."
            ) from exc

        available_ffs = set(get_available_force_fields())
        if ff_name not in available_ffs:
            raise ValueError(f"Unknown or unavailable OpenFF force field: {ff_name!r}.")

        with rdBase.BlockLogs():
            if src_kind == "smiles":
                rdmol = Chem.MolFromSmiles(src_val.strip())
                if rdmol is None:
                    raise ValueError(f"Invalid SMILES string: {src_val.strip()!r}")
                rdmol = Chem.AddHs(rdmol)
                params = AllChem.ETKDGv3()
                params.randomSeed = 42
                if AllChem.EmbedMolecule(rdmol, params) != 0:
                    raise RuntimeError("RDKit 3D conformer generation failed for SMILES.")
                AllChem.MMFFOptimizeMolecule(rdmol)
            else:
                sdf_text = _resolve_input_path(src_val).read_text(encoding="utf-8") if src_kind == "input_path" else src_val
                rdmol = Chem.MolFromMolBlock(sdf_text, removeHs=False)
                if rdmol is None:
                    raise ValueError("Could not parse SDF/MOL ligand structure.")
                if rdmol.GetNumConformers() == 0:
                    raise ValueError("SDF input must include 3D coordinates.")
                rdmol = Chem.AddHs(rdmol, addCoords=True)

        mol = Molecule.from_rdkit(rdmol, allow_undefined_stereo=False)
        mol.assign_partial_charges(partial_charge_method=charge_method)

        ff = ForceField(ff_name)
        interchange = ff.create_interchange(mol.to_topology())

        collections = interchange.collections
        n_bonds = len(collections["Bonds"].key_map) if "Bonds" in collections else int(mol.n_bonds)
        n_angles = len(collections["Angles"].key_map) if "Angles" in collections else 0
        n_torsions = len(collections["ProperTorsions"].key_map) if "ProperTorsions" in collections else 0
        n_impropers = len(collections["ImproperTorsions"].key_map) if "ImproperTorsions" in collections else 0

        system = interchange.to_openmm()
        integrator = openmm.VerletIntegrator(0.001 * openmm.unit.picoseconds)
        platform = openmm.Platform.getPlatformByName("Reference")
        context = openmm.Context(system, integrator, platform)
        context.setPositions(interchange.positions.to_openmm())
        pe_kcal = context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(
            openmm.unit.kilocalories_per_mole
        )
        if not math.isfinite(pe_kcal):
            raise RuntimeError("OpenMM System validation produced a non-finite potential energy.")

        force_names = [f.getName() for f in system.getForces()]
        charges = [round(float(q.magnitude), 6) for q in mol.partial_charges]
        xml_text = openmm.XmlSerializer.serialize(system) if export_openmm_xml else None

        saved_dir: str | None = None
        output_files: dict[str, str] = {}
        if output_dir is not None:
            if not isinstance(output_dir, str) or not output_dir.strip():
                raise ValueError("output_dir must be null or a non-empty directory path.")
            dest = Path(output_dir.strip()).expanduser().resolve()
            dest.mkdir(parents=True, exist_ok=True)
            saved_dir = str(dest)

            xml_path = dest / "openmm_system.xml"
            xml_path.write_text(xml_text or openmm.XmlSerializer.serialize(system), encoding="utf-8")
            output_files["openmm_xml"] = str(xml_path)

            prmtop_path = dest / "ligand.prmtop"
            inpcrd_path = dest / "ligand.inpcrd"
            interchange.to_prmtop(str(prmtop_path))
            interchange.to_inpcrd(str(inpcrd_path))
            output_files["prmtop"] = str(prmtop_path)
            output_files["inpcrd"] = str(inpcrd_path)

            if interchange.box is None:
                interchange.box = [4.0, 4.0, 4.0] * off_unit.nanometer
            gro_path = dest / "ligand.gro"
            top_path = dest / "ligand.top"
            interchange.to_gro(str(gro_path))
            interchange.to_top(str(top_path))
            output_files["gro"] = str(gro_path)
            output_files["top"] = str(top_path)

    return {
        "operation": "parameterize",
        "backend": "openff",
        "openff_toolkit_version": str(openff.toolkit.__version__),
        "openff_interchange_version": str(openff.interchange.__version__),
        "force_field": ff_name,
        "charge_method": charge_method,
        "smiles": mol.to_smiles(explicit_hydrogens=False),
        "n_atoms": int(mol.n_atoms),
        "n_bonds": int(n_bonds),
        "n_angles": int(n_angles),
        "n_torsions": int(n_torsions),
        "n_impropers": int(n_impropers),
        "total_charge": round(float(sum(charges)), 6),
        "min_partial_charge": round(float(min(charges)), 6),
        "max_partial_charge": round(float(max(charges)), 6),
        "partial_charges": charges,
        "openmm_system_validated": True,
        "openmm_num_forces": int(system.getNumForces()),
        "openmm_force_names": force_names,
        "openmm_potential_energy_kcal_mol": round(float(pe_kcal), 6),
        "openmm_system_xml": xml_text,
        "output_dir": saved_dir,
        "output_files": output_files,
    }


def call(
    smiles: str | None = None,
    sdf: str | None = None,
    input_path: str | None = None,
    force_field: str = "openff-2.2.0.offxml",
    charge_method: str = "am1bcc",
    export_openmm_xml: bool = False,
    output_dir: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    """Execute OpenFF parameterization and wrap the result or error in a ZymeKit envelope."""
    try:
        return {
            "ok": True,
            "tool": "openff",
            "result": run(
                smiles,
                sdf,
                input_path,
                force_field,
                charge_method,
                export_openmm_xml,
                output_dir,
                timeout,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError, ImportError, TypeError, OSError) as exc:
        return {"ok": False, "tool": "openff", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "openff", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
