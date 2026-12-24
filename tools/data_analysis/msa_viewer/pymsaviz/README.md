# pyMSAviz

Export publication-ready static multiple sequence alignment figures in PNG, SVG, and PDF formats.

## What It Does

pyMSAviz is a Matplotlib-based multiple sequence alignment visualization library designed to produce crisp, publication-ready static figures in PNG, SVG, and PDF formats. Its clean layout controls, chemical-property color schemes, and optional annotation tracks make it ideal for supplementary figures and automated reporting pipelines.

In ZymeKit, the standalone API accepts aligned residue rows along with optional labels, wrap length, consensus track, count track, and grid settings, exporting the rendered static figure files.

**Scientific use cases:**
- Documenting enzyme alignments and highlighting conserved active-site motifs.
- Generating manuscript-ready MSA panels programmatically from earlier alignment runs.

## How It Works

The adapter wraps uniform-length alignment rows ($L$) at `wrap_length` columns, renders each residue tile colored by chemical property or conservation identity, and optionally overlays a per-column consensus sequence and residue count track before saving to the requested output format.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pymsaviz}`):

```bash
cd tools/data_analysis/msa_viewer/pymsaviz
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pymsaviz}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `biopython==1.88`, `matplotlib==3.11.2`, `pymsaviz==0.5.0`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/msa_viewer/pymsaviz/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("pymsaviz", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run pymsaviz --input tools/data_analysis/msa_viewer/pymsaviz/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/msa_viewer/pymsaviz/api.py < tools/data_analysis/msa_viewer/pymsaviz/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/msa_viewer/pymsaviz/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array[string]` | Yes | — |  |
| `labels` | `array[string]` | No | `null` |  |
| `wrap_length` | `integer` | No | `60` | MsaViz wrap_length in columns |
| `show_consensus` | `boolean` | No | `true` | Draw the consensus track |
| `show_count` | `boolean` | No | `true` | Display residue counts |
| `show_grid` | `boolean` | No | `false` | Outline cells |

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
- https://github.com/moshi4/pyMSAviz
```

### License

```yaml
data: unverified
installed_distributions:
  biopython:
    license: LicenseRef-Biopython-License-Agreement
    version: '1.88'
  matplotlib:
    license: See distribution license
    version: 3.11.2
  pymsaviz:
    license: MIT
    version: 0.5.0
redistribution: Review original terms before distributing.
reference: https://github.com/moshi4/pyMSAviz
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{pymsaviz,
  title = {pyMSAviz},
  howpublished = {\url{https://github.com/moshi4/pyMSAviz}}
}
```
