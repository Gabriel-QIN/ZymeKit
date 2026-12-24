# Logomaker

Plot per-column sequence logos from aligned residue strings using Logomaker. Upstream repository: [Logomaker](https://github.com/jbkinney/logomaker).

## What It Does
- Accepts aligned amino acid or nucleotide strings and optional labels and stacking order, exporting sequence logo figure artifacts. Used to visualize conserved binding motifs, catalytic triads, and position-specific residue preferences.

## How It Works
Counts observed residue frequencies $f_{c, a}$ at each alignment column $c$ (excluding gap characters `-`, which contribute zero height) and stacks glyphs according to `stack_order` (`big_on_top`, `small_on_top`, or `fixed`).

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-logomaker}`):

```bash
cd tools/data_analysis/scientific_visualization/logomaker
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-logomaker}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `matplotlib==3.11.2`, `logomaker==0.8.7`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/scientific_visualization/logomaker/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("logomaker", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run logomaker --input tools/data_analysis/scientific_visualization/logomaker/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/scientific_visualization/logomaker/api.py < tools/data_analysis/scientific_visualization/logomaker/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/scientific_visualization/logomaker/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array[string]` | Yes | — |  |
| `labels` | `array[string]` | No | `null` |  |
| `stack_order` | `string` | No | `"big_on_top"` | Letter stacking order Choices: `big_on_top`, `small_on_top`, `fixed`. |

| Output Field | Type | Description |
|---|---|---|
| `files` | `array[string]` | Created artifact paths |
| `columns` | `integer` | Alignment width |
| `row_count` | `integer` | Number of displayed records |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/jbkinney/logomaker
```

### License

```yaml
data: unverified
installed_distributions:
  logomaker:
    license: See distribution license
    version: 0.8.7
  matplotlib:
    license: See distribution license
    version: 3.11.2
redistribution: Review upstream terms before distributing.
reference: https://github.com/jbkinney/logomaker
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{logomaker,
  title = {Logomaker},
  howpublished = {\url{https://github.com/jbkinney/logomaker}}
}
```
