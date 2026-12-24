# Weighted Sum

Score and rank alternatives using a weighted linear combination of normalized criteria. Upstream repository: [Weighted Sum](https://github.com/scipy/scipy).

## What It Does
- Accepts a numeric criteria matrix, nonnegative weights, and optional directions, returning ranked item indices and composite scores. Used for fast, interpretable multi-objective triage of enzyme variants and virtual screening hits.

## How It Works
Normalizes each criterion column (aligned to maximization) and computes the weighted linear score:

$$S_i = \sum_{j=1}^{M} \tilde{w}_j \, \tilde{x}_{ij}, \qquad \tilde{w}_j = \frac{w_j}{\sum_{m=1}^{M} w_m}$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-weighted-sum}`):

```bash
cd tools/data_analysis/ranking_and_selection/weighted_sum
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-weighted-sum}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `pymcdm==1.4.1`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/ranking_and_selection/weighted_sum/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("weighted_sum", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run weighted_sum --input tools/data_analysis/ranking_and_selection/weighted_sum/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/weighted_sum/api.py < tools/data_analysis/ranking_and_selection/weighted_sum/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/weighted_sum/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — |  |
| `weights` | `array[number]` | Yes | — |  |
| `directions` | `array[integer]` | No | `null` |  |

| Output Field | Type | Description |
|---|---|---|
| `order` | `array[integer]` | Zero-based item indices |
| `scores` | `array[number]` | Values in ranked order |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/kotbaton/pymcdm
- https://doi.org/10.1007/978-3-642-48318-9
```

### License

```yaml
data: unverified
installed_distributions:
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
  pymcdm:
    license: MIT
    version: 1.4.1
redistribution: Review upstream terms before distributing.
reference: https://github.com/kotbaton/pymcdm
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{weighted_sum,
  title = {Weighted Sum},
  howpublished = {\url{https://github.com/kotbaton/pymcdm}}
}
```
