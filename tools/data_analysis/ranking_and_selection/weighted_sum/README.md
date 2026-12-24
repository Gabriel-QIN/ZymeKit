# Weighted Sum

Score and rank alternatives using a weighted linear combination of normalized criteria.

## What It Does

Weighted Sum scoring is a fast, transparent multi-criteria ranking method that aggregates normalized objective columns into a single composite score using user-specified weights. Because every contribution is additive and directly inspectable, it is widely used for first-pass triage of large candidate tables before more nuanced Pareto or diversity-aware selection.

In ZymeKit, the standalone API accepts a numeric criteria matrix, nonnegative weights, and optional optimization directions, returning ranked item indices and composite weighted scores.

**Scientific use cases:**
- Fast, interpretable multi-objective triage of enzyme variants and virtual screening hits.
- Testing sensitivity of candidate rankings to different priority weights across experimental metrics.

## How It Works

Each criterion column is aligned to maximization and normalized to a comparable scale $\tilde{x}_{ij}$. The composite score for candidate $i$ is then the weighted linear combination under normalized weights $\tilde{w}_j$:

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

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/ranking_and_selection/weighted_sum/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("weighted_sum", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run weighted_sum --input tools/data_analysis/ranking_and_selection/weighted_sum/examples/request.json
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
redistribution: Review original terms before distributing.
reference: https://github.com/kotbaton/pymcdm
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{weighted_sum,
  title = {Weighted Sum},
  howpublished = {\url{https://github.com/kotbaton/pymcdm}}
}
```
