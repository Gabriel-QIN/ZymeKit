# PDB2PQR + APBS

![PDB2PQR + APBS Banner](assets/banner.jpg)

**PDB2PQR + APBS** combines biomolecular structure preparation and Poisson–Boltzmann continuum electrostatics to compute pH-dependent protonation states, partial charges, atomic radii, and 3D electrostatic potential maps across protein and enzyme surfaces.

First, `pdb2pqr` reconstructs missing heavy atoms and hydrogens, predicts residue-specific $\mathrm{p}K_a$ shifts via PROPKA3 at the target `ph`, optimizes hydrogen-bonding networks, and assigns continuum force-field charges and radii (`PARSE`, `AMBER`, `CHARMM`, `TYL06`, `PEOEPB`, or `SWANSON`) to emit a `.pqr` structure and `.in` solver configuration. Next, Adaptive Poisson–Boltzmann Solver (`apbs`) solves the linearized Poisson–Boltzmann equation on a multigrid 3D lattice:

$$-\nabla \cdot [\varepsilon(\mathbf{r}) \nabla \phi(\mathbf{r})] + \bar{\kappa}^2(\mathbf{r})\,\phi(\mathbf{r}) = \frac{4\pi e_c}{k_B T} \rho_f(\mathbf{r})$$

In enzyme discovery and engineering, PDB2PQR + APBS is used to map active-site and surface electrostatic patches across pH regimes, diagnose charge-complementarity shifts from surface mutations, and prepare protonated structures for continuum electrostatics or MD simulations.

**In ZymeKit:** This wrapper executes `pdb2pqr` (with PROPKA3 titration) and `apbs` locally on an input PDB file or inline PDB text, returning total protein charge, global electrostatic energy, and OpenDX 3D potential grid statistics (`min_potential`, `max_potential`, `mean_potential`, `positive_fraction`) with optional `.pqr`, `.in`, and `.dx` export.

## Installation & Model Weights

This toolkit uses the `pdb2pqr` and `apbs` command-line tools (no model weights required).

```bash
# Check an existing environment containing pdb2pqr and apbs
PYTHON_BIN=/path/to/env/bin/python ./install.sh --check
```

To install into a Conda prefix:

```bash
TOOL_PREFIX=/path/to/env ./install.sh
```

**Environment variables**:

- `PDB2PQR_BIN`, `APBS_BIN`: optional explicit executable overrides if `pdb2pqr` or `apbs` is outside `PATH`.
- `TOOL_PREFIX`: target Conda prefix for `./install.sh`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify pdb2pqr_apbs
python zymekit.py run pdb2pqr_apbs --example
python zymekit.py run pdb2pqr_apbs --file tools/molecular_modeling/ligand_parameterization_and_electrostatics/pdb2pqr_apbs/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/ligand_parameterization_and_electrostatics/pdb2pqr_apbs
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | No | `null` | Path to input PDB file (mutually exclusive with `pdb`). |
| `pdb` | `string \| null` | No | `null` | Inline PDB coordinate text. |
| `force_field` | `string` | No | `"PARSE"` | Force field (`PARSE`, `AMBER`, `CHARMM`, `TYL06`, `PEOEPB`, `SWANSON`). |
| `ph` | `number` | No | `7.0` | Target pH in `(0, 14]` for PROPKA3 titration. |
| `chain` | `string \| null` | No | `null` | Optional single-character chain ID to isolate. |
| `drop_water` | `boolean` | No | `true` | Remove water molecules prior to parameterization. |
| `run_apbs` | `boolean` | No | `true` | Execute APBS Poisson–Boltzmann solver after PDB2PQR. |
| `ionic_strength` | `number` | No | `0.0` | Symmetric 1:1 ion concentration in mol/L (`[0.0, 2.0]`). |
| `solute_dielectric` | `number` | No | `2.0` | Interior solute dielectric constant (`pdie`). |
| `solvent_dielectric` | `number` | No | `78.54` | Exterior solvent dielectric constant (`sdie`). |
| `output_dir` | `string \| null` | No | `null` | Optional directory to save `.pqr`, `.in`, and `.dx` artifacts. |
| `timeout` | `integer` | No | `180` | Subprocess timeout in seconds (`[10, 600]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"electrostatics"`. |
| `backend` | `string` | Always `"pdb2pqr+apbs"`. |
| `pdb2pqr_version` | `string` | Detected `pdb2pqr` version string. |
| `apbs_version` | `string \| null` | Detected `apbs` version string. |
| `force_field` | `string` | Force field used. |
| `ph` | `number` | Target titration pH. |
| `chain` | `string` | Isolated chain ID or `"All"`. |
| `atom_count` | `integer` | Number of atoms in generated PQR. |
| `residue_count` | `integer` | Number of residues in generated PQR. |
| `total_charge` | `number` | Net PQR partial charge in elementary charges ($e$). |
| `apbs_executed` | `boolean` | Whether APBS solved the PB grid. |
| `global_elec_energy_kj_mol` | `number \| null` | Global net electrostatic energy in kJ/mol. |
| `grid_counts` | `array \| null` | 3D OpenDX grid dimensions `[nx, ny, nz]`. |
| `grid_origin` | `array \| null` | 3D grid origin in Å. |
| `grid_spacing` | `array \| null` | Grid spacing `[dx, dy, dz]` in Å. |
| `min_potential` | `number \| null` | Minimum grid electrostatic potential ($k_B T / e$). |
| `max_potential` | `number \| null` | Maximum grid electrostatic potential ($k_B T / e$). |
| `mean_potential` | `number \| null` | Mean grid electrostatic potential ($k_B T / e$). |
| `std_potential` | `number \| null` | Standard deviation of grid potential ($k_B T / e$). |
| `positive_fraction` | `number \| null` | Fraction of grid points with positive potential. |
| `output_dir` | `string \| null` | Directory containing exported files, if requested. |
| `output_pqr` | `string \| null` | Saved `.pqr` file path, if requested. |
| `output_in` | `string \| null` | Saved APBS `.in` file path, if requested. |
| `output_dx` | `string \| null` | Saved OpenDX `.dx` potential map path, if requested. |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; ubiquitin (`1ubi.pdb`, 76 residues) completes PDB2PQR + APBS in ~2–4 seconds. Larger multi-domain enzymes scale with grid dimensions (`dime`) and atom count.
- **Non-standard ligands/cofactors**: Standard PDB2PQR force fields cover canonical amino acids and nucleic acids; HETATM ligands without a `--ligand` MOL2 template are skipped by PDB2PQR.
- **Chain selection**: Use `chain` on multi-subunit complexes when evaluating a single catalytic domain.

## Sources & Citation

**Source**:
- https://github.com/Electrostatics/pdb2pqr
- https://github.com/Electrostatics/apbs
- https://doi.org/10.1002/pro.3280

**License**: BSD-3-Clause

**Citation**:
```bibtex
@article{jurrus2018improvements,
  author = {Jurrus, Elizabeth and Engel, Dave and Star, Keith and Monson, Kyle and Brandi, Juan and Felberg, Lisa E. and Brookes, David H. and Wilson, Leighton and Chen, Jiahui and Liles, Karina and Chun, Minju and Li, Peter and Gohara, David W. and Dolinsky, Todd and Konecny, Robert and Koes, David R. and Nielsen, Jens Erik and Head-Gordon, Teresa and Geng, Weihua and Krasny, Robert and Wei, Guo-Wei and Holst, Michael J. and McCammon, J. Andrew and Baker, Nathan A.},
  title = {Improvements to the {APBS} biomolecular solvation software suite},
  journal = {Protein Science},
  volume = {27},
  number = {1},
  pages = {112--128},
  year = {2018},
  doi = {10.1002/pro.3280}
}
```
