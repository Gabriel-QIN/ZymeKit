# MutComputeX (Stability Oracle)

![MutComputeX (Stability Oracle) Banner](assets/banner.jpg)

**MutComputeX / Stability Oracle** is a 3D atomic microenvironment graph transformer (`SiameseGraphormer`, built on the MutComputeXGT backbone) for predicting mutation-induced thermodynamic stability changes ($\Delta\Delta G$, kcal/mol) directly from 3D protein structures.

For each target residue in a PDB structure, the model masks the side chain and backbone atoms of the queried residue, extracts all surrounding heavy atoms within a 10 Å microenvironment sphere along with atomic element types, solvent-accessible surface area (SASA), and partial charges, and evaluates all 20 amino acid substitutions via a Siamese Graph Transformer trained on the cDNA117K thermodynamic permutation dataset (`stability_oracle_cdna117k.pt`).

In enzyme engineering, 3D microenvironment scoring identifies buried packing defects and surface stabilizing substitutions to improve thermostability ($T_m$) without disrupting catalytic geometry.

**In ZymeKit:** Executes local PyTorch inference with the official `danny305/StabilityOracle` (`MutComputeXGT`) model and `stability_oracle_cdna117k.pt` checkpoint (`api.py` and `schema.json`). Note: the older 3D-ResNet `danny305/MutComputeX` repository does not publish its PDB-to-9-channel voxelizer and targets AMD ROCm TensorFlow `channels_first`; Stability Oracle is the successor from the same laboratory with open PyTorch weights and direct raw-atom PDB graph input.

## Installation & Model Weights

Install Python dependencies into a dedicated Conda environment:

```bash
chmod +x install.sh
./install.sh
./install.sh --check
```

Clone `danny305/StabilityOracle` (which includes `models/stability_oracle_cdna117k.pt`) and set `MUTCOMPUTEX_DATA`:

```bash
export MUTCOMPUTEX_DATA=/path/to/MutComputeX
```

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify mutcomputex
python zymekit.py run mutcomputex --example
python zymekit.py run mutcomputex --file tools/protein_engineering/mutation_effects/mutcomputex/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["predictions"])
```

```bash
cd tools/protein_engineering/mutation_effects/mutcomputex
MUTCOMPUTEX_DATA=/path/to/MutComputeX python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | string | Yes | — | Path to input PDB structure file. |
| `mutations` | array[string] | Yes | — | 1-indexed point mutations (e.g. `["L8A", "I44A", "K48R"]`). |
| `chain` | string | No | `"A"` | Chain identifier in the PDB structure. |
| `radius` | number | No | `10.0` | Microenvironment cutoff radius in Å around the target CA atom. |
| `model_path` | string | No | `null` | Optional explicit path to local StabilityOracle repo or `.pt` checkpoint. |
| `device` | string | No | `"auto"` | Compute device (`"auto"`, `"cuda"`, or `"cpu"`). |

| Output Field | Type | Description |
|---|---|---|
| `tool` | string | Toolkit identifier (`"mutcomputex"`). |
| `model` | string | Resolved model and checkpoint label. |
| `units` | string | `"kcal/mol"`. |
| `sign_convention` | string | `"negative ddG = stabilizing, positive ddG = destabilizing"`. |
| `predictions` | array[object] | Per-mutation `{mutation, position, pdb_resseq, wildtype, mutant, ddG, microenvironment_atoms, best_stabilizing_mutation, best_stabilizing_ddG}`. |

## Limitations & Troubleshooting

- Requires local `StabilityOracle` code and `stability_oracle_cdna117k.pt` weights under `MUTCOMPUTEX_DATA`; missing assets fail cleanly without network downloads.
- Scores single-point substitutions from 3D atomic microenvironments; multi-mutant epistasis is not modeled directly.
- When ChargeFW2 partial charges are unavailable, standard Amber/CHARMM heavy-atom partial charges and BioPython ShrakeRupley SASA are computed directly from the input PDB.

## Sources & Citation

**Source**:
- https://github.com/danny305/StabilityOracle
- https://github.com/danny305/MutComputeX
- https://doi.org/10.1038/s41467-024-49780-2

**License**: MIT

**Citation**:
```bibtex
@article{diaz2024stability,
  title = {Stability Oracle: a structure-based graph-transformer framework for identifying stabilizing mutations},
  author = {Diaz, Daniel J. and Gong, Chengyue and Ouyang-Zhang, Jeffrey and Loy, James M. and Wells, Jordan and Yang, David and Ellington, Andrew D. and Dimakis, Alex G. and Klivans, Adam R.},
  journal = {Nature Communications},
  year = {2024},
  volume = {15},
  pages = {6170},
  doi = {10.1038/s41467-024-49780-2}
}
```
