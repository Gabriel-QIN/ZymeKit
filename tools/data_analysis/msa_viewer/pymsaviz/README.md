# pyMSAviz

Export publication-ready static multiple sequence alignment figures in PNG, SVG, and PDF formats. Upstream repository: [pyMSAviz](https://github.com/moshi4/pyMSAviz).

## What It Does
- Accepts aligned residue rows and optional labels, wrap length, consensus track, count track, and grid settings, and outputs static figure files. Used for documenting enzyme alignments, highlighting active-site motifs, and generating manuscript-ready MSA panels.

## How It Works
Wraps alignment rows of length $L$ at `wrap_length` columns, colors residues by chemical property or conservation identity, and optionally overlays the per-column consensus sequence and residue counts.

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

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/msa_viewer/pymsaviz/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("pymsaviz", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run pymsaviz --input tools/data_analysis/msa_viewer/pymsaviz/examples/request.json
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
redistribution: Review upstream terms before distributing.
reference: https://github.com/moshi4/pyMSAviz
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{pymsaviz,
  title = {pyMSAviz},
  howpublished = {\url{https://github.com/moshi4/pyMSAviz}}
}
```
