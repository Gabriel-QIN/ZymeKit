# gmx_MMPBSA

![gmx_MMPBSA Banner](assets/banner.jpg)

**gmx_MMPBSA** computes end-state binding free energies (MM/GBSA and MM/PBSA, ΔG_bind) and per-residue energy decompositions directly from GROMACS trajectories and topologies using AmberTools (`MMPBSA.py` / `sander` / `pbsa`).

**In ZymeKit:** This standalone wrapper runs `gmx_MMPBSA -O -nogui` on a GROMACS structure (`.tpr` or `.pdb`), index (`.ndx`), trajectory (`.xtc`, `.trr`, or `.pdb`), and optional topology (`.top`), returning the parsed ΔG_bind energy components, ranked per-residue energy decomposition table, and raw `.dat` report files.

## Installation

```bash
# Check an existing gmx_MMPBSA environment
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check

# Install into a dedicated Conda environment
TOOL_PREFIX=/path/to/environments/gmx_mmpbsa bash install.sh
```

**Environment variables**:

- `GMX_MMPBSA_BINARY`: optional explicit path to the `gmx_MMPBSA` executable.
- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.
- `PYTHON_BIN`: Python interpreter used by `install.sh --check`.

## Quickstart

```bash
cd tools/molecular_modeling/molecular_dynamics_analysis/gmx_mmpbsa
python api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["delta_g_bind_kcal_mol"], result["per_residue_decomp"][:5])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `structure_path` | `string` | Yes | — | Path to GROMACS structure file (`.tpr` or `.pdb`). |
| `index_path` | `string` | Yes | — | Path to GROMACS index file (`.ndx`). |
| `trajectory_path` | `string` | Yes | — | Path to GROMACS trajectory file (`.xtc`, `.trr`, or `.pdb`). |
| `complex_groups` | `array` | Yes | — | Two-element list `[receptor_group, ligand_group]`. |
| `topology_path` | `string \| null` | No | `null` | Optional GROMACS topology file (`.top`). |
| `method` | `string` | No | `"gb"` | `"gb"` (MM/GBSA) or `"pb"` (MM/PBSA). |
| `startframe` / `endframe` / `interval` | `integer` | No | `1` / `10` / `1` | Trajectory frame range and stride. |
| `temperature` | `number` | No | `298.15` | Temperature in Kelvin. |
| `igb` | `integer` | No | `5` | Generalized Born model (`1`, `2`, `5`, `7`, `8`). |
| `saltcon` | `number` | No | `0.15` | Salt concentration in M (ionic strength). |
| `forcefield` | `string` | No | `"oldff/leaprc.ff99SB,leaprc.gaff"` | Comma-separated AMBER leaprc force fields. |
| `decomp` | `boolean` | No | `true` | Run per-residue energy decomposition (`idecomp=1`). |
| `print_res` | `string` | No | `"within 4"` | Residue selection for decomposition output. |
| `threads` | `integer` | No | `2` | OpenMP thread count. |
| `timeout` | `integer` | No | `600` | Subprocess timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `backend` | `string` | Always `"gmx_MMPBSA"`. |
| `backend_version` | `string` | Installed `gmx_MMPBSA` version string. |
| `method` | `string` | `"gb"` or `"pb"`. |
| `delta_g_bind_kcal_mol` | `number` | Mean ΔG_bind (kcal/mol). |
| `delta_g_bind_sd` | `number \| null` | Standard deviation of ΔG_bind (kcal/mol). |
| `delta_components` | `object` | Parsed energy terms (vdW, electrostatic, polar/nonpolar solvation, gas/solv totals). |
| `per_residue_decomp` | `array` | Per-residue energy contributions sorted from most favorable. |
| `results_dat` | `string` | Full `FINAL_RESULTS_MMPBSA.dat` output. |
| `decomp_dat` | `string \| null` | Full `FINAL_DECOMP_MMPBSA.dat` output (when `decomp=true`). |

## Sources & Citation

- Source: https://github.com/Valdes-Tresanco-MS/gmx_MMPBSA
- License: GPL-3.0
- Valdés-Tresanco, M. S., Valdés-Tresanco, M. E., Valiente, P. A. & Moreno, E. gmx_MMPBSA: A New Tool to Perform End-State Free Energy Calculations with GROMACS. *J. Chem. Theory Comput.* 17, 6281–6291 (2021). https://doi.org/10.1021/acs.jctc.1c00645
