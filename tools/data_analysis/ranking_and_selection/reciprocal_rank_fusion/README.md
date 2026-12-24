# Reciprocal Rank Fusion (RRF)

Combine multiple ranked candidate lists into a single consensus ranking using Reciprocal Rank Fusion.

## What It Does

Reciprocal Rank Fusion (RRF) merges multiple ranked candidate lists into a single consensus ordering using only ordinal rank positions. Because it ignores raw score magnitudes and distributions, it combines outputs from heterogeneous models or experimental assays robustly without requiring scale calibration.

In ZymeKit, the standalone API accepts multiple input rankings together with a smoothing constant $k$ and returns the fused item ordering and corresponding RRF scores.

**Scientific use cases:**
- Ensembling protein fitness predictors, docking scores, inverse-folding likelihoods, and sequence-based filters into one consensus shortlist.
- Combining multi-assay experimental rankings where raw readouts occupy incomparable units.

## How It Works

RRF assigns each candidate $d$ the sum of reciprocal rank contributions across every list $r \in R$ in which it appears:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_r(d)}$$

Here $\text{rank}_r(d)$ is the 1-based position of candidate $d$ in ranking $r$, and the smoothing constant $k > 0$ dampens the influence of extreme top-rank outliers.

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

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("reciprocal_rank_fusion", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run reciprocal_rank_fusion --input tools/data_analysis/ranking_and_selection/reciprocal_rank_fusion/examples/request.json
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
redistribution: Review original terms before distributing.
reference: https://github.com/AmenRa/ranx
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{reciprocal_rank_fusion,
  title = {Reciprocal Rank Fusion},
  howpublished = {\url{https://github.com/AmenRa/ranx}}
}
```
