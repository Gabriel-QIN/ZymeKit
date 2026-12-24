# Dash Bio AlignmentChart

Generate an interactive HTML multiple sequence alignment (MSA) chart using Dash Bio AlignmentChart.

## What It Does

Dash Bio AlignmentChart renders interactive, browser-ready multiple sequence alignment (MSA) views with scrolling, conservation tracks, and customizable residue color schemes. It makes dense alignments easier to explore during sequence curation and active-site inspection than plain text FASTA files.

In ZymeKit, the standalone API accepts aligned residue strings (plus optional labels and styling settings) and exports an interactive HTML alignment chart artifact.

**Scientific use cases:**
- Visually inspecting conserved catalytic residues, gap distributions, and pairwise sequence variation across homologous enzyme families.
- Sharing interactive alignment views directly inside notebooks, reports, or web dashboards.

## How It Works

The adapter validates that all input MSA rows share uniform length $L$, serializes them with their sequence labels into a FASTA-style payload, and embeds them into a Dash Bio `AlignmentChart` specification configured with per-column conservation and the requested color scheme.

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

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/msa_viewer/dash_bio_alignmentchart/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("dash_bio_alignmentchart", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run dash_bio_alignmentchart --input tools/data_analysis/msa_viewer/dash_bio_alignmentchart/examples/request.json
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
redistribution: Review original terms before distributing.
reference: https://github.com/plotly/dash-bio
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{dash_bio_alignmentchart,
  title = {Dash Bio AlignmentChart},
  howpublished = {\url{https://github.com/plotly/dash-bio}}
}
```
