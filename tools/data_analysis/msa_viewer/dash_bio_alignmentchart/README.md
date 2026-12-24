# Dash Bio AlignmentChart

Generate an interactive HTML multiple sequence alignment (MSA) chart using Dash Bio AlignmentChart. Upstream repository: [Dash Bio AlignmentChart](https://github.com/plotly/dash-bio).

## What It Does
- Accepts aligned residue strings (and optional labels/styling options) and exports an interactive alignment view artifact. Useful for inspecting conserved catalytic residues, gap distributions, and pairwise sequence variation in enzyme families.

## How It Works
Formats the input MSA rows of uniform length $L$ into a FASTA-style payload and renders a Dash Bio `AlignmentChart` specification with per-column conservation and optional color schemes.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-dash-bio-alignmentchart}`):

```bash
cd tools/data_analysis/msa_viewer/dash_bio_alignmentchart
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-dash-bio-alignmentchart}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `dash==4.5.2`, `dash-bio==1.0.2`, `six==1.17.0`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/msa_viewer/dash_bio_alignmentchart/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("dash_bio_alignmentchart", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run dash_bio_alignmentchart --input tools/data_analysis/msa_viewer/dash_bio_alignmentchart/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/msa_viewer/dash_bio_alignmentchart/api.py < tools/data_analysis/msa_viewer/dash_bio_alignmentchart/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/msa_viewer/dash_bio_alignmentchart/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array[string]` | Yes | — |  |
| `labels` | `array[string]` | No | `null` |  |
| `show_consensus` | `boolean` | No | `true` | AlignmentChart showconsensus track |
| `show_conservation` | `boolean` | No | `true` | Draw the conservation bars |
| `show_gap` | `boolean` | No | `true` | Draw the gap track |
| `overview` | `string` | No | `"slider"` | Overview style Choices: `slider`, `heatmap`, `none`. |
| `tile_width` | `integer` | No | `16` | Tile width in pixels |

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
- https://github.com/plotly/dash-bio
```

### License

```yaml
data: unverified
installed_distributions:
  dash:
    license: MIT
    version: 4.5.2
  dash-bio:
    license: MIT License
    version: 1.0.2
  six:
    license: MIT
    version: 1.17.0
redistribution: Review upstream terms before distributing.
reference: https://github.com/plotly/dash-bio
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{dash_bio_alignmentchart,
  title = {Dash Bio AlignmentChart},
  howpublished = {\url{https://github.com/plotly/dash-bio}}
}
```
