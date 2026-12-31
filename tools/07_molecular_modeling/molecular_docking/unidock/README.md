# Uni-Dock

![Uni-Dock Banner](assets/banner.jpg)

**Uni-Dock** is a GPU-accelerated molecular docking engine designed for high-throughput protein–ligand pose prediction and virtual screening. It speeds up AutoDock Vina-style conformational search by more than three orders of magnitude on NVIDIA GPUs while supporting multiple empirical scoring functions and search modes.

Uni-Dock maps Monte Carlo iterated local search trajectories across GPU threads, evaluating pairwise steric, hydrophobic, hydrogen-bond, and torsional terms under the `vina` or `vinardo` scoring function inside a user-defined 3D binding box:

$$\Delta G_{\text{Uni-Dock}} = \frac{c_{\text{inter}} + c_{\text{intra}}}{1 + w_{\text{rot}} N_{\text{rot}}}, \qquad c = \sum_{i < j} f_{t_i t_j}(r_{ij}).$$

It supports preset GPU/CPU search profiles (`fast`, `balance`, `detail`) as well as explicit exhaustiveness control and single-pose `score_only` evaluation.

In enzyme discovery and engineering, Uni-Dock enables rapid screening of substrate libraries, transition-state mimics, and inhibitors against wild-type and mutant active-site pockets, providing ranked docking poses for downstream interaction profiling and molecular dynamics setup.

**In ZymeKit:** This wrapper executes `unidock` on GPU (`--gpu_batch`) or CPU (`--ligand`), automatically preparing receptor PDB structures to PDBQT via Open Babel (`obabel`) and ligand SMILES or SDF inputs to PDBQT via RDKit and Meeko (such as [`examples/receptor_1ubi.pdb`](examples/receptor_1ubi.pdb) and [`examples/ligand_ethanol.sdf`](examples/ligand_ethanol.sdf)), returning ranked affinities, RMSD bounds, and docked `poses_pdbqt`.

## Installation & Model Weights

This toolkit requires no neural-network weights; it wraps the compiled `unidock` binary alongside `obabel`, `rdkit`, and `meeko`.

```bash
# Check an existing Uni-Dock environment
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check
```

To create a dedicated Conda environment:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

**Environment variables**:

- `UNIDOCK_BINARY`, `OBABEL_BINARY`: optional explicit executable paths overriding `PATH` lookup.
- `CUDA_VISIBLE_DEVICES`: respected when selecting GPU (`device="auto"` or `"cuda"`).
- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify unidock
python zymekit.py run unidock --example
python zymekit.py run unidock --file tools/molecular_modeling/molecular_docking/unidock/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["affinity_kcal_mol"], result["pose_count"])
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_docking/unidock
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `"dock"` | Docking search (`"dock"`) or single-pose scoring (`"score_only"`). |
| `receptor_pdbqt` | `string \| null` | No | `null` | Inline prepared receptor PDBQT text (mutually exclusive with `receptor_pdb`). |
| `receptor_pdb` | `string \| null` | No | `null` | Inline receptor PDB text (converted to rigid PDBQT with `obabel`). |
| `ligand_pdbqt` | `string \| null` | No | `null` | Inline prepared ligand PDBQT text. |
| `ligand_sdf` | `string \| null` | No | `null` | Inline 3D MDL SDF ligand text (prepared via RDKit + Meeko). |
| `ligand_smiles` | `string \| null` | No | `null` | Inline ligand SMILES string (3D embedded via RDKit + Meeko). |
| `center` | `array \| null` | No | `null` | Binding box center `[x, y, z]` in Ångströms. |
| `size` | `array \| null` | No | `null` | Binding box dimensions `[sx, sy, sz]` in Ångströms (default `[20, 20, 20]`). |
| `scoring` | `string` | No | `"vina"` | Scoring function: `"vina"` or `"vinardo"`. |
| `search_mode` | `string \| null` | No | `"fast"` | Preset search mode (`"fast"`, `"balance"`, `"detail"`), or `null` to use `exhaustiveness`. |
| `exhaustiveness` | `integer` | No | `8` | Monte Carlo exhaustiveness when `search_mode` is `null` (`[1, 128]`). |
| `num_modes` | `integer` | No | `5` | Maximum number of output poses (`[1, 20]`). |
| `seed` | `integer` | No | `42` | Random seed for conformer embedding and docking. |
| `device` | `string` | No | `"auto"` | Device policy: `"auto"`, `"cuda"` (requires visible GPU), or `"cpu"`. |
| `timeout` | `integer` | No | `120` | Subprocess timeout in seconds (`[5, 600]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Executed operation (`"dock"` or `"score_only"`). |
| `backend` | `string` | Always `"unidock"`. |
| `unidock_version` | `string` | Installed Uni-Dock version banner. |
| `device` | `string` | Actual device used (`"cuda"` or `"cpu"`). |
| `scoring` | `string` | Scoring function applied (`"vina"` or `"vinardo"`). |
| `search_mode` | `string \| null` | Search mode applied for `"dock"`, or `null`. |
| `affinity_kcal_mol` | `number \| null` | Best predicted binding affinity in $\mathrm{kcal\,mol^{-1}}$. |
| `pose_count` | `integer` | Number of ranked binding poses returned. |
| `poses` | `array` | List of pose summaries (`mode`, `affinity_kcal_mol`, `rmsd_lb`, `rmsd_ub`). |
| `poses_pdbqt` | `string \| null` | Multi-model PDBQT output text for docked poses. |

## Limitations & Troubleshooting

- **Hardware**: GPU docking (`--gpu_batch`) requires a CUDA-capable NVIDIA GPU; `device="cuda"` fails explicitly when no GPU is visible (`CUDA_VISIBLE_DEVICES=""`), while `device="auto"` falls back cleanly to CPU (`--ligand`).
- **Scoring functions**: Both `vina` and `vinardo` compute grid maps on the fly from `receptor_pdb`/`receptor_pdbqt`; AutoDock4 (`ad4`) requires external AutoGrid4 `.map` files and is not exposed here.
- **3D ligand placement for `score_only`**: `score_only` evaluates the supplied 3D ligand pose inside `[center, size]`; supply `ligand_sdf` or `ligand_pdbqt` positioned inside the binding pocket.

## Sources & Citation

**Source**:
- https://github.com/dptech-corp/Uni-Dock
- https://doi.org/10.1021/acs.jctc.2c01145

**License**: Apache-2.0

**Citation**:
```bibtex
@article{yu2023unidock,
  author = {Yu, Yue and Cai, Chun and Wang, Jiazhen and Bo, Zonghua and Zhu, Zhengdan and Zheng, Hang},
  title = {{Uni-Dock}: GPU-Accelerated Docking Enables Ultralarge Virtual Screening},
  journal = {Journal of Chemical Theory and Computation},
  volume = {19},
  number = {11},
  pages = {3336--3345},
  year = {2023},
  doi = {10.1021/acs.jctc.2c01145}
}
```
