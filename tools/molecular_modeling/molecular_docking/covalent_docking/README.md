# Covalent Docking

![Covalent Docking Banner](assets/banner.jpg)

**Covalent Docking** models enzyme–inhibitor and enzyme–substrate covalent complexes using AutoDock Vina 1.2 flexible-sidechain docking paired with Meeko's `CovalentBuilder`.

In `covalent` mode, the target catalytic residue (e.g., catalytic Cys, Ser, Thr, Lys, or Tyr) is excised from the rigid receptor via `mk_prepare_receptor.py`, and the covalently linked sidechain–ligand adduct (`CA–CB–Nu–Ligand`) is aligned onto the crystallographic `Cα–Cβ` anchor atoms using `meeko.covalentbuilder.CovalentBuilder` and docked as a flexible residue with AutoDock Vina 1.2. In `prereactive` mode, the free electrophilic ligand is docked against the rigid receptor plus a flexible catalytic nucleophile sidechain, reporting both binding affinity and nucleophilic attack distance ($d_{\mathrm{Nu\cdots L}}$).

In biocatalysis and covalent drug design, this workflow evaluates steric complementarity of acyl-enzyme or Michael-adduct intermediates and prioritizes pre-reactive warhead poses near catalytic Cys/Ser nucleophiles.

**In ZymeKit:** Executes local Meeko receptor/adduct preparation and AutoDock Vina 1.2 docking from a receptor PDB, ligand SMILES, and `CHAIN:RESNAME:RESNUM` catalytic residue specification.

## Installation & Model Weights

Create the Conda environment and run the self-test:

```bash
TOOL_PREFIX=/path/to/covalent_docking ./install.sh
TOOL_PREFIX=/path/to/covalent_docking ./install.sh --check
```

No external model weights are required.

## Quickstart

Run via the unified CLI:

```bash
python zymekit.py verify covalent_docking
python zymekit.py run covalent_docking --example
python zymekit.py run covalent_docking --file tools/molecular_modeling/molecular_docking/covalent_docking/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["best_score_kcal_mol"], result["pose_count"])
```

```bash
cd tools/molecular_modeling/molecular_docking/covalent_docking
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `receptor_pdb` | string \| null | No* | `null` | Inline receptor PDB text (mutually exclusive with `receptor_path`). |
| `receptor_path` | string \| null | No* | `null` | Path to receptor `.pdb` file. |
| `ligand_smiles` | string | Yes | — | SMILES of the covalent `CA–CB–Nu–Ligand` adduct (`covalent`) or free ligand (`prereactive`). |
| `reactive_residue` | string | Yes | — | Target catalytic residue in `CHAIN:RESNAME:RESNUM` format (e.g. `A:CYS:25`). |
| `mode` | string | No | `"covalent"` | `"covalent"` (tethered flexible-sidechain adduct) or `"prereactive"` (free ligand + flexible sidechain). |
| `tether_smarts` | string \| null | No | `null` | SMARTS matching the sidechain anchor in `ligand_smiles` (auto-selected for CYS/SER/THR/LYS/TYR). |
| `tether_atom_indices` | integer[2] \| null | No | `[0, 1]` | Indices in `tether_smarts` corresponding to `[CA, CB]`. |
| `center` | number[3] \| null | No | `null` | Docking box center `[x, y, z]` in Å (auto-centered on nucleophile if `null`). |
| `size` | number[3] \| null | No | `[20, 20, 20]` | Docking box dimensions `[sx, sy, sz]` in Å. |
| `exhaustiveness` | integer | No | `4` | AutoDock Vina global search exhaustiveness (1–64). |
| `num_modes` | integer | No | `5` | Maximum number of docked poses (1–20). |
| `cpu` | integer | No | `2` | Number of CPU threads (1–16). |
| `seed` | integer | No | `42` | Random seed. |
| `include_poses_pdbqt` | boolean | No | `false` | Return full multi-model docked PDBQT text. |

| Output Field | Type | Description |
|---|---|---|
| `backend` | string | Always `"meeko_vina"`. |
| `vina_version` | string | Installed AutoDock Vina version. |
| `meeko_version` | string | Installed Meeko version. |
| `mode` | string | Executed docking mode (`"covalent"` or `"prereactive"`). |
| `reactive_residue` | string | Normalized `CHAIN:RESNAME:RESNUM` identifier. |
| `ligand_smiles` | string | Input SMILES string. |
| `center` | number[3] | Docking box center used (Å). |
| `size` | number[3] | Docking box size used (Å). |
| `best_score_kcal_mol` | number | Best covalent complex score or pre-reactive binding affinity (kcal/mol). |
| `pose_count` | integer | Number of docked poses returned. |
| `poses` | array | Per-pose `{mode, score_kcal_mol, inter_kcal_mol, intra_kcal_mol, min_nucleophile_distance_a}`. |
| `poses_pdbqt` | string \| null | Multi-model PDBQT output when `include_poses_pdbqt=true`. |

## Limitations & Troubleshooting

- **Covalent adduct SMILES**: In `mode="covalent"`, `ligand_smiles` must represent the post-reaction sidechain–ligand adduct starting from the `Cα–Cβ–Nu` anchor (e.g., `CCS...` for Cys, `CCO...` for Ser) so `CovalentBuilder` can superpose `Cα–Cβ` onto the crystal structure.
- **CPU execution**: AutoDock Vina 1.2 runs on CPU (`cpu` threads).

## Sources & Citation

**Source**:
- https://github.com/ccsb-scripps/AutoDock-Vina
- https://github.com/forlilab/Meeko

**License**: Apache-2.0 (AutoDock Vina) / LGPL-2.1 (Meeko)

**Citation**:
```bibtex
@article{eberhardt2021vina12,
  title = {AutoDock Vina 1.2.0: New Docking Methods, Expanded Force Field, and Python Bindings},
  author = {Eberhardt, Jerome and Santos-Martins, Diogo and Tillack, Andreas F. and Forli, Stefano},
  journal = {Journal of Chemical Information and Modeling},
  volume = {61},
  number = {8},
  pages = {3891--3898},
  year = {2021},
  doi = {10.1021/acs.jcim.1c00203}
}
```
