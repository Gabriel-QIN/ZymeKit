# GNINA

![GNINA Banner](assets/banner.jpg)

**GNINA** is a deep-learning molecular docking framework that extends AutoDock Vina with 3D convolutional neural network (CNN) scoring functions to improve pose selection and binding-affinity estimation. It addresses the limitations of purely empirical docking potentials when ranking ligand conformations in complex protein pockets.

GNINA combines physics-inspired empirical docking energy terms with 3D CNN models trained on voxelized grids of receptor and ligand atom densities. For a candidate pose $\mathbf{x}$, the empirical Vina score is evaluated alongside the CNN pose probability $p_{\mathrm{CNN}}(\mathbf{x})$ and CNN-predicted affinity:

$$\Delta G_{\mathrm{Vina}}(\mathbf{x}) = \sum_{k} w_k\, f_k(\mathbf{x}), \qquad \mathrm{CNNscore}(\mathbf{x}) = p_{\mathrm{CNN}}(\mathbf{x}) \in [0, 1]$$

The framework accepts receptor and ligand structures and supports single-pose scoring, local gradient-based minimization, and full search-box docking on CPU or GPU.

In enzyme discovery and engineering, GNINA is used to rescore and refine substrate or inhibitor poses in catalytic pockets, filter out physically implausible docked conformations, and prioritize active-site mutations or virtual screening hits using combined empirical and deep-learning scores.

**In ZymeKit:** This wrapper executes the local GNINA binary (`gnina`) on inline receptor and ligand PDBQT inputs for CNN pose scoring (`score_only`), local minimization (`minimize`), or search-box docking (`dock`) on CPU or GPU, returning empirical affinity, CNN score, and CNN affinity. It also supports offline inspection of GNINA's built-in `atom_types` and scoring `terms` tables (`query_table`).

## Installation & Model Weights

Put the official GNINA executable on PATH or set `GNINA_BINARY` to the trusted Linux x86-64 1.3.3 binary and run `bash install.sh`. Before copying a new binary, the installer checks its SHA-256 digest against the tested release. Existing installations are checked by version output and table tests. Add `$HOME/.local/gnina-1.3.3/bin` or `$TOOL_PREFIX/bin` to PATH.

An explicit `TOOL_PREFIX` selects `$TOOL_PREFIX/bin/gnina` even when a different copy is on PATH. `PYTHON_BIN` selects the Python interpreter separately. Relative paths, including `GNINA_BINARY`, resolve from the calling directory. Without an explicit prefix, the installer tries PATH and then the default prefix. It reuses an existing executable without a proxy. The offline `--check` command never installs files and fails if the selected executable is missing.

From this directory, verify the selected runtime and run the example.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

Tested build v1.3.3, revision 6fe1ce2. The tested executable SHA-256 is `3340c1f49cd3c7c84d8699182a1c6af13c7fa2a22448d1204640446106f72172`. Python 3.10 or later uses only the standard library. This operation needs no model weights or database.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run gnina --example
python zymekit.py run gnina --file tools/molecular_modeling/molecular_docking/gnina/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_docking/gnina
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | no | `'score_only'` |  |
| `receptor` | `string / null` | no | `—` |  |
| `ligand` | `string / null` | no | `—` |  |
| `center` | `array / null` | no | `—` |  |
| `size` | `array / null` | no | `None` |  |
| `exhaustiveness` | `integer` | no | `2` |  |
| `num_modes` | `integer` | no | `3` |  |
| `seed` | `integer` | no | `42` |  |
| `device` | `string` | no | `'cpu'` |  |
| `table` | `string` | no | `'atom_types'` |  |
| `prefix` | `string` | no | `''` |  |
| `timeout` | `integer` | no | `120` |  |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; see `schema.json`. |

## Limitations & Troubleshooting

No CNN inference, docking, affinity estimates or pose scoring. Property names and numeric units follow the installed build.

If table parsing fails, verify the native version. Older builds may not expose the same flags or columns.

## Sources & Citation

**Source**:
- https://github.com/gnina/gnina
- https://doi.org/10.1186/s13321-021-00522-2

**Citation**:
```bibtex
@article{mcnutt2021gnina,
  author = {McNutt, Andrew T. and Francoeur, Paul and Aggarwal, Rishal and Masuda, Tomohide and Meli, Rocco and Ragoza, Matthew and Sunseri, Jocelyn and Koes, David Ryan},
  title = {{GNINA} 1.0: molecular docking with deep learning},
  journal = {Journal of Cheminformatics},
  year = {2021},
  volume = {13},
  number = {1},
  pages = {43},
  doi = {10.1186/s13321-021-00522-2}
}
```
