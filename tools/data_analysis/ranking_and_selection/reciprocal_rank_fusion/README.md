# Reciprocal Rank Fusion (RRF)

Combine multiple ranked candidate lists into a single consensus ranking using Reciprocal Rank Fusion. Upstream repository: [Reciprocal Rank Fusion (RRF)](https://github.com/scipy/scipy).

## What It Does
- Accepts multiple rankings (from heterogeneous models or assays) and smoothing constant $k$, returning the fused item order and RRF scores. Used to ensemble protein fitness predictors, docking scores, and sequence-based filters without calibrating raw score scales.

## How It Works
Assigns each item $d$ the sum of reciprocal ranks across all ranking lists $r \in R$:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_r(d)}$$

where $\text{rank}_r(d)$ is the 1-based position of item $d$ in ranking $r$ and $k > 0$ dampens top-rank outliers.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-reciprocal-rank-fusion}`):

```bash
cd tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-reciprocal-rank-fusion}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `ranx==0.3.21`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("reciprocal_rank_fusion", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run reciprocal_rank_fusion --input tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/api.py < tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rankings` | `array[array]` | Yes | — |  |
| `offset` | `integer` | No | `60` |  |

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
- https://github.com/AmenRa/ranx
- https://doi.org/10.1145/1571941.1572114
```

### License

```yaml
data: unverified
installed_distributions:
  ranx:
    license: MIT License
    version: 0.3.21
redistribution: Review upstream terms before distributing.
reference: https://github.com/AmenRa/ranx
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{reciprocal_rank_fusion,
  title = {Reciprocal Rank Fusion},
  howpublished = {\url{https://github.com/AmenRa/ranx}}
}
```
