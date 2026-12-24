# AutoDock Vina – PDBQT splitting

![AutoDock Vina Banner](assets/banner.jpg)

Split a supplied PDBQT ensemble using AutoDock Vina's vina_split utility.

## What It Does

AutoDock Vina is one of the most widely used open-source molecular docking engines for predicting small-molecule binding poses and estimating binding free energies in protein and enzyme active sites. It achieves fast, accurate pose generation across virtual screening campaigns using a multi-threaded empirical scoring function and iterated local search.

In ZymeKit, this standalone API wraps AutoDock Vina's `vina_split` utility to split an existing PDBQT ensemble file into individual pose records and audit atom counts per model. It does not run docking searches directly.

**Scientific use cases:**
- Extracting individual docked ligand poses or flexible-residue records from a multi-model PDBQT output file.
- Auditing atom counts across split PDBQT models before downstream rescoring, interaction profiling, or visualization.

## How It Works

The adapter invokes the `vina_split` executable distributed with AutoDock Vina to separate `MODEL` blocks and flexible-residue entries from a saved PDBQT file while tracking original model numbers independently from generated output filenames.

### Mathematical formulation

AutoDock Vina scores each ligand pose using an empirical free-energy function summing weighted steric, hydrophobic, and hydrogen-bond pairwise terms over inter- and intra-molecular atom pairs $(i, j)$ at distance $r_{ij}$, scaled by the number of rotatable bonds $N_{\text{rot}}$:

$$\Delta G_{\text{Vina}} = \frac{c_{\text{inter}} + c_{\text{intra}}}{1 + w_{\text{rot}} N_{\text{rot}}}, \qquad c = \sum_{i < j} f_{t_i t_j}(r_{ij}).$$

More negative $\Delta G_{\text{Vina}}$ values (in $\mathrm{kcal\,mol^{-1}}$) indicate stronger predicted binding affinity.

- **Original repository**: [ccsb-scripps/AutoDock-Vina](https://github.com/ccsb-scripps/AutoDock-Vina)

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/molecular_docking/autodock_vina/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("autodock_vina", **req)
```

```bash
python zymekit.py run autodock_vina --input tools/molecular_modeling/molecular_docking/autodock_vina/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_docking/autodock_vina
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The [ethanol file](examples/ethanol.pdbqt) was generated from CCO using Open Babel 3.1 with 2D coordinates and enclosed in a single MODEL block. It demonstrates file splitting only. The [Python example](example.py) and [MCP request](examples/request.json) use the same inputs.

```python
from api import run
from example import request

result = run(**request)
assert result["operation"] == "dock"
assert result["pose_count"] >= 1
```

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/ccsb-scripps/AutoDock-Vina
- https://github.com/ccsb-scripps/AutoDock-Vina/releases
```

### License

```yaml
software: Apache-2.0 (Vina 1.2.3)
data: Illustrative ethanol file generated using Open Babel.
weights: None required
reference: https://github.com/ccsb-scripps/AutoDock-Vina
redistribution: Keep original notices and review dependency licenses.
```

### Citation

```bibtex
@misc{autodock_vina,
  title = {AutoDock Vina},
  howpublished = {\url{https://github.com/ccsb-scripps/AutoDock-Vina}}
}
```
