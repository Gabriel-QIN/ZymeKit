# GNINA – native definition tables

Inspect the built-in GNINA atom type or term table.

## What It Does

GNINA is a deep-learning molecular docking framework that extends AutoDock Vina with 3D convolutional neural network (CNN) scoring functions to improve pose selection and virtual screening enrichment. By evaluating spatial grids of receptor and ligand atoms, it captures non-linear binding-pocket complementarity beyond classical empirical terms.

In ZymeKit, this standalone API provides a read-only inspection utility for a local GNINA build: it returns the built-in atom-type table or empirical term-name table, optionally filtered by a name prefix, without requiring a receptor, ligand, or GPU.

**Scientific use cases:**
- Auditing available atom types and scoring-term names compiled into a local GNINA binary.
- Verifying build metadata and term definitions offline prior to configuring docking workflows.

## How It Works

The adapter invokes GNINA's two read-only definition flags to retrieve its built-in atom-type definitions and scoring-term names, parsing each table's native text layout and applying any requested prefix filter.

### Empirical and CNN docking scoring

For reference, GNINA combines a physics-inspired empirical docking energy (AutoDock Vina term) with a 3D convolutional neural network (CNN) pose score. For a pose $\mathbf{x}$ with predicted binding probability $p_{\mathrm{CNN}}(\mathbf{x})$, the CNN affinity score is reported alongside the empirical binding score:

$$\Delta G_{\mathrm{Vina}}(\mathbf{x}) = \sum_{k} w_k\, f_k(\mathbf{x}), \qquad \mathrm{CNNscore}(\mathbf{x}) = p_{\mathrm{CNN}}(\mathbf{x}) \in [0, 1]$$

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/molecular_docking/gnina/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("gnina", **req)
```

```bash
python zymekit.py run gnina --input tools/molecular_modeling/molecular_docking/gnina/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_docking/gnina
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The example queries the Oxygen prefix in the installed program. The [Python example](example.py) and [MCP request](examples/request.json) use the same inputs.

```python
from api import run
from example import request

result = run(**request)
assert result["operation"] == "score_only"
assert "cnn_score" in result
```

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/gnina/gnina
- https://github.com/gnina/gnina/releases
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://github.com/gnina/gnina
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{gnina,
  title = {GNINA},
  howpublished = {\url{https://github.com/gnina/gnina}}
}
```
