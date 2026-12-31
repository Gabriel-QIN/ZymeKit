# MD Complex Setup

![MD Complex Setup Banner](assets/banner.jpg)

Generates ready-to-run OpenMM and GROMACS molecular dynamics setup scripts for four biomolecular system types: `protein_only`, `protein_protein`, `protein_nucleic`, and `protein_ligand`.

## Usage

```bash
python api.py --example
python api.py --json '{"mode": "protein_ligand", "pdb_name": "complex.pdb", "ligand_sdf": "substrate.sdf"}'
```

## Notes

Includes an optional `environment.yml` recipe for creating an isolated OpenMM/GROMACS/OpenFF environment.
