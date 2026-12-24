# Logomaker

Plot per-column sequence logos from aligned residue strings using Logomaker.

## What It Does

Logomaker is a Python library for generating clean, customizable sequence logos from multiple sequence alignments, probability matrices, or information-content matrices. Sequence logos provide an intuitive visual summary of positional conservation, motif specificity, and residue preferences across protein and nucleic-acid families.

In ZymeKit, the standalone API accepts aligned amino-acid or nucleotide strings along with optional labels and glyph stacking order, exporting sequence logo figure artifacts.

**Scientific use cases:**
- Visualizing conserved substrate-binding motifs, catalytic triads, and active-site signatures.
- Inspecting position-specific amino-acid enrichment across evolved variant libraries.

## How It Works

The adapter tallies observed residue frequencies $f_{c, a}$ at each alignment column $c$—ignoring gap characters `-`, which contribute zero height—and arranges character glyphs according to the selected `stack_order` (`big_on_top`, `small_on_top`, or `fixed`). It then renders the resulting matrix via Logomaker into the requested static figure artifact.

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

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/scientific_visualization/logomaker/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("logomaker", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run logomaker --input tools/data_analysis/scientific_visualization/logomaker/examples/request.json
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
redistribution: Review original terms before distributing.
reference: https://github.com/jbkinney/logomaker
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{logomaker,
  title = {Logomaker},
  howpublished = {\url{https://github.com/jbkinney/logomaker}}
}
```
