"""Generate OpenMM & GROMACS MD simulation scripts for protein, protein-protein, protein-nucleic, and protein-ligand systems."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent

MODE_PROFILES: dict[str, dict[str, Any]] = {
    "protein_only": {
        "label": "Protein Monomer MD",
        "forcefield_openmm": ["amber14-all.xml", "amber14/tip3pfb.xml"],
        "forcefield_gromacs": "amber99sb-ildn / tip3p",
        "preprocessing": ["pdbfixer (add missing atoms/hydrogens at target pH)", "neutralize + NaCl ionic strength"],
        "restraints": "C-alpha position restraints during NVT/NPT equilibration (1000 kJ/mol/nm^2)",
        "notes": "Standard soluble enzyme stability and loop-dynamics protocol.",
    },
    "protein_protein": {
        "label": "Protein–Protein Complex MD",
        "forcefield_openmm": ["amber14-all.xml", "amber14/tip3pfb.xml"],
        "forcefield_gromacs": "amber99sb-ildn / tip3p",
        "preprocessing": ["keep all chains in single PDB", "pdbfixer per-chain terminal capping", "verify interface protonation"],
        "restraints": "Heavy-atom backbone restraints across all chains during equilibration; monitor interface RMSD & buried SASA",
        "notes": "Suitable for enzyme dimers, multimers, and designed binders (e.g., BindCraft2/BoltzGen).",
    },
    "protein_nucleic": {
        "label": "Protein–Nucleic Acid (DNA/RNA) Complex MD",
        "forcefield_openmm": ["amber14/protein.ff14SB.xml", "amber14/DNA.OL15.xml", "amber14/RNA.OL3.xml", "amber14/tip3pfb.xml"],
        "forcefield_gromacs": "amber14sb_OL15 / tip3p (with Mg2+ if required)",
        "preprocessing": ["verify nucleic chain names (5'->3')", "add Mg2+ / K+ counter-ions to neutralize phosphate backbone", "pdbfixer keeping HETATM ions"],
        "restraints": "Restrain nucleic base pairs and protein backbone during minimization + NVT/NPT",
        "notes": "Designed for CRISPR/Cas9, PE-RT reverse transcriptases, and RNA/DNA-binding enzymes.",
    },
    "protein_ligand": {
        "label": "Protein–Small Molecule (Holo-Enzyme) MD",
        "forcefield_openmm": ["amber14-all.xml", "amber14/tip3pfb.xml", "openff-2.1.0 (Sage) or GAFF2/AM1-BCC"],
        "forcefield_gromacs": "amber99sb-ildn + ACPYPE/GAFF2 (AM1-BCC ligand topology)",
        "preprocessing": ["prepare receptor with PDB2PQR at assay pH", "parameterize substrate/cofactor SDF via OpenFF or AmberTools antechamber/tleap", "assemble holo complex"],
        "restraints": "Restrain protein backbone + ligand heavy atoms during NVT/NPT; release in production and track catalytic distance",
        "notes": "Pairs directly with pubchem_lookup, ambertools, and openff for substrate/cofactor MD.",
    },
}


def _render_openmm_script(mode: str, pdb_name: str, ligand_sdf: str | None, temp_k: float, ph: float, ns: float, ionic_m: float) -> str:
    steps = max(1000, int(ns * 500_000))  # 2 fs timestep
    ff_list = MODE_PROFILES[mode]["forcefield_openmm"]
    ff_code = ", ".join(repr(x) for x in ff_list if "openff" not in x.lower())
    lig_block = ""
    if mode == "protein_ligand":
        lig_block = f"""# Optional OpenFF Sage ligand parameterization:
from openff.toolkit import Molecule
from openmmforcefields.generators import SMIRNOFFTemplateGenerator
ligand = Molecule.from_file({ligand_sdf or "ligand.sdf"!r})
smirnoff = SMIRNOFFTemplateGenerator(molecules=[ligand])
forcefield.registerTemplateGenerator(smirnoff.generator)
# Combine protein + ligand topologies via openmm.app.Modeller before solvation.
"""
    return f'''"""Auto-generated OpenMM MD script ({mode}) — {MODE_PROFILES[mode]["label"]}."""
from openmm import unit, LangevinMiddleIntegrator, MonteCarloBarostat, Platform
from openmm.app import PDBFile, ForceField, Modeller, Simulation, PME, HBonds, StateDataReporter, DCDReporter

pdb = PDBFile({pdb_name!r})
forcefield = ForceField({ff_code})
{lig_block}
modeller = Modeller(pdb.topology, pdb.positions)
modeller.addHydrogens(forcefield, pH={ph})
modeller.addSolvent(forcefield, model="tip3p", padding=1.0 * unit.nanometers, ionicStrength={ionic_m} * unit.molar)

system = forcefield.createSystem(
    modeller.topology,
    nonbondedMethod=PME,
    nonbondedCutoff=1.0 * unit.nanometers,
    constraints=HBonds,
)
system.addForce(MonteCarloBarostat(1.0 * unit.bar, {temp_k} * unit.kelvin))
integrator = LangevinMiddleIntegrator({temp_k} * unit.kelvin, 1.0 / unit.picosecond, 0.002 * unit.picoseconds)
simulation = Simulation(modeller.topology, system, integrator)
simulation.context.setPositions(modeller.positions)
simulation.minimizeEnergy()
simulation.reporters.append(DCDReporter("trajectory.dcd", 5000))
simulation.reporters.append(StateDataReporter("md.log", 5000, step=True, potentialEnergy=True, temperature=True, density=True))
simulation.step({steps})
'''


def _render_gromacs_script(mode: str, pdb_name: str, temp_k: float, ionic_m: float, ns: float) -> str:
    nsteps = max(1000, int(ns * 500_000))
    ff = "amber14sb_OL15" if mode == "protein_nucleic" else "amber99sb-ildn"
    return f'''#!/usr/bin/env bash
# Auto-generated GROMACS MD workflow ({mode}) — {MODE_PROFILES[mode]["label"]}
set -euo pipefail
PDB="{pdb_name}"
gmx pdb2gmx -f "$PDB" -o processed.gro -ff {ff} -water tip3p -ignh
gmx editconf -f processed.gro -o boxed.gro -c -d 1.0 -bt dodecahedron
gmx solvate -cp boxed.gro -cs spc216.gro -o solvated.gro -p topol.top
gmx grompp -f ions.mdp -c solvated.gro -p topol.top -o ions.tpr -maxwarn 1
echo "SOL" | gmx genion -s ions.tpr -o ionized.gro -p topol.top -pname NA -nname CL -neutral -conc {ionic_m}
# Next: run energy minimization (em.mdp), NVT ({temp_k} K), NPT (1 bar), and production ({nsteps} steps @ 2 fs).
'''


def run(
    mode: str = "protein_only",
    pdb_name: str = "input.pdb",
    ligand_sdf: str | None = None,
    temperature_k: float = 300.0,
    ph: float = 7.0,
    duration_ns: float = 10.0,
    ionic_strength_m: float = 0.15,
    output_dir: str | None = None,
    **_: Any,
) -> dict[str, Any]:
    """Generate ready-to-run OpenMM & GROMACS MD setup scripts for any of the 4 biomolecular complex modes."""
    m = (mode or "protein_only").strip().lower()
    if m not in MODE_PROFILES:
        raise ValueError(f"Unsupported mode {mode!r}. Choose from: {sorted(MODE_PROFILES)}")

    openmm_code = _render_openmm_script(m, pdb_name, ligand_sdf, float(temperature_k), float(ph), float(duration_ns), float(ionic_strength_m))
    gromacs_code = _render_gromacs_script(m, pdb_name, float(temperature_k), float(ionic_strength_m), float(duration_ns))

    written: list[str] = []
    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        omm_path = out / f"run_openmm_{m}.py"
        gmx_path = out / f"run_gromacs_{m}.sh"
        omm_path.write_text(openmm_code, encoding="utf-8")
        gmx_path.write_text(gromacs_code, encoding="utf-8")
        written = [str(omm_path), str(gmx_path)]

    return {
        "ok": True,
        "tool": "md_complex_setup",
        "mode": m,
        "profile": MODE_PROFILES[m],
        "parameters": {
            "pdb_name": pdb_name,
            "ligand_sdf": ligand_sdf,
            "temperature_k": float(temperature_k),
            "ph": float(ph),
            "duration_ns": float(duration_ns),
            "ionic_strength_m": float(ionic_strength_m),
        },
        "environment_yaml": str(TOOL_ROOT / "environment.yml"),
        "openmm_script": openmm_code,
        "gromacs_script": gromacs_code,
        "written_files": written,
    }


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="4-mode MD simulation workflow generator")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        print(json.dumps({"ok": True, "tool": "md_complex_setup", "result": run(**payload)}, allow_nan=False))
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
