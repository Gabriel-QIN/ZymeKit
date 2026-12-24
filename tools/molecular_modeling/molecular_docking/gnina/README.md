# GNINA – native definition tables

Inspect the built-in GNINA atom type or term table.

## What It Does

Inspect the built-in GNINA atom type or term table. Optionally select a name prefix.

Audit the definitions supplied by a local build without a receptor, ligand or GPU.

## How It Works

GNINA publishes built-in atom definitions and term names through two read-only flags. Each table uses a different text format.

### Empirical and CNN docking scoring

GNINA combines a physics-inspired empirical docking energy (AutoDock Vina term) with a 3D convolutional neural network (CNN) pose score. For a pose $\mathbf{x}$ with predicted binding probability $p_{\mathrm{CNN}}(\mathbf{x})$, the CNN affinity score is reported alongside the empirical binding score:

$$\Delta G_{\mathrm{Vina}}(\mathbf{x}) = \sum_{k} w_k\, f_k(\mathbf{x}), \qquad \mathrm{CNNscore}(\mathbf{x}) = p_{\mathrm{CNN}}(\mathbf{x}) \in [0, 1]$$

Upstream repository: [gnina/gnina (GitHub)](https://github.com/gnina/gnina).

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

Run via the unified `zyme_tools` Python API, the `zyme_tools.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zyme_tools

req = json.loads(Path("tools/molecular_modeling/molecular_docking/gnina/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("gnina", **req)
```

```bash
python zyme_tools.py run gnina --input tools/molecular_modeling/molecular_docking/gnina/examples/request.json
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
redistribution: Review upstream terms before distributing.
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
