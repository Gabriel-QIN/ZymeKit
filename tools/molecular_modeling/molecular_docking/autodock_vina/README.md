# AutoDock Vina

![AutoDock Vina Banner](assets/banner.jpg)

**AutoDock Vina** is an open-source molecular docking engine for predicting small-molecule binding poses and estimating binding free energies in protein and enzyme active sites. It addresses the core structure-based modeling task of placing flexible ligands into a binding pocket and ranking candidate conformations efficiently.

AutoDock Vina combines an iterated local search global optimizer with an empirical scoring function that sums weighted steric, hydrophobic, and hydrogen-bond pairwise terms over inter- and intra-molecular atom pairs $(i, j)$ at distance $r_{ij}$, scaled by the number of rotatable bonds $N_{\text{rot}}$:

$$\Delta G_{\text{Vina}} = \frac{c_{\text{inter}} + c_{\text{intra}}}{1 + w_{\text{rot}} N_{\text{rot}}}, \qquad c = \sum_{i < j} f_{t_i t_j}(r_{ij}).$$

More negative $\Delta G_{\text{Vina}}$ values (in $\mathrm{kcal\,mol^{-1}}$) indicate stronger predicted binding affinity. Prepared receptor and ligand structures are supplied in PDBQT format together with a 3D search box.

In enzyme discovery and engineering, AutoDock Vina is used to dock substrates, intermediates, and inhibitors into wild-type or mutant active sites, compare binding orientations across engineered variants, and prioritize candidate ligands for downstream interaction profiling or molecular dynamics simulations.

**In ZymeKit:** This wrapper runs AutoDock Vina (`vina`) locally on inline PDBQT receptor and ligand inputs for docking (`dock`), single-pose scoring (`score_only`), or local energy optimization (`local_only`), returning binding affinities, RMSD bounds, and docked PDBQT output. It also supports splitting multi-model PDBQT ensembles into individual pose and flexible-residue records via `vina_split` (`split_pdbqt`).

## Installation & Model Weights

Add `vina_split` to PATH. On Ubuntu 22.04 the `autodock-vina` distribution includes this program. Alternatively set `VINA_SPLIT_BINARY` to a verified original executable and run `bash install.sh`. Add `$HOME/.local/vina-split/bin` or `$TOOL_PREFIX/bin` to PATH.

An explicit `TOOL_PREFIX` selects `$TOOL_PREFIX/bin/vina_split` even when a different copy is on PATH. `PYTHON_BIN` selects the Python interpreter separately. Relative paths, including `VINA_SPLIT_BINARY`, resolve from the calling directory. Without an explicit prefix, the installer tries PATH and then the default prefix. It reuses an existing executable without a proxy. The offline `--check` command never installs files and fails if the selected executable is missing.

From this directory, verify the selected runtime and run the example.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

Tested with vina_split 1.2.3 from package 1.2.3-2. Python 3.10 or later uses only the standard library. This operation needs no model weights or database.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run autodock_vina --example
python zymekit.py run autodock_vina --file tools/molecular_modeling/molecular_docking/autodock_vina/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_docking/autodock_vina
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | no | `'dock'` |  |
| `receptor_pdbqt` | `string / null` | no | `—` |  |
| `ligand_pdbqt` | `string / null` | no | `—` |  |
| `center` | `array / null` | no | `—` |  |
| `size` | `array / null` | no | `None` |  |
| `exhaustiveness` | `integer` | no | `2` |  |
| `num_modes` | `integer` | no | `5` |  |
| `seed` | `integer` | no | `42` |  |
| `pdbqt` | `string / null` | no | `—` |  |
| `include_text` | `boolean` | no | `True` |  |
| `timeout` | `integer` | no | `120` |  |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; see `schema.json`. |

## Limitations & Troubleshooting

No docking, pose optimization or binding scores. The bundled example contains no flexible side chains.

Supply a distinct numeric identifier and ENDMDL for each MODEL. An unwrapped ligand file is rejected.

## Sources & Citation

**Source**:
- https://github.com/ccsb-scripps/AutoDock-Vina
- https://doi.org/10.1021/acs.jcim.1c00203
- https://doi.org/10.1002/jcc.21334

**License**: Apache-2.0 (Vina 1.2.3)

**Citation**:
```bibtex
@article{eberhardt2021autodock,
  author = {Eberhardt, Jerome and Santos-Martins, Diogo and Tillack, Andreas F. and Forli, Stefano},
  title = {{AutoDock Vina} 1.2.0: New Docking Methods, Expanded Force Field, and {Python} Bindings},
  journal = {Journal of Chemical Information and Modeling},
  year = {2021},
  volume = {61},
  number = {8},
  pages = {3891--3898},
  doi = {10.1021/acs.jcim.1c00203}
}

@article{trott2010autodock,
  author = {Trott, Oleg and Olson, Arthur J.},
  title = {{AutoDock Vina}: improving the speed and accuracy of docking with a new scoring function, efficient optimization, and multithreading},
  journal = {Journal of Computational Chemistry},
  year = {2010},
  volume = {31},
  number = {2},
  pages = {455--461},
  doi = {10.1002/jcc.21334}
}
```
