# TOPSIS

Rank multi-criteria alternatives by relative closeness to the positive and negative ideal solutions.

## What It Does

TOPSIS (Technique for Order of Preference by Similarity to Ideal Solution) ranks multi-criteria alternatives by measuring each candidate's geometric distance to both the best possible (positive ideal) and worst possible (negative ideal) profile. It offers an intuitive, reproducible compromise ranking when heterogeneous metrics must be weighed together in a single shortlist.

In ZymeKit, the standalone API accepts a decision matrix, nonnegative column weights, and objective directions (`1` maximize, `-1` minimize), returning ranked item indices and closeness scores in $[0, 1]$.

**Scientific use cases:**
- Ranking enzyme variants across heterogeneous metrics such as catalytic efficiency ($k_{\text{cat}}/K_m$), melting temperature ($T_m$), and predicted solubility.
- Comparing candidate designs under explicit stakeholder-chosen criterion weights.

## How It Works

TOPSIS normalizes each criterion column to $[0, 1]$, flips minimization (cost) columns to maximization, and multiplies by normalized weights $w_j$ ($\sum_j w_j = 1$) to form weighted scores $v_{ij}$. Each alternative is then scored by its relative closeness to the positive ideal $v^+$ versus the negative ideal $v^-$:

$$C_i = \frac{\|v_i - v^-\|_2}{\|v_i - v^+\|_2 + \|v_i - v^-\|_2} \in [0, 1]$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-topsis}`):

```bash
cd tools/data_analysis/ranking_and_selection/topsis
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-topsis}"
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

request = json.loads(Path("tools/data_analysis/ranking_and_selection/topsis/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("topsis", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run topsis --input tools/data_analysis/ranking_and_selection/topsis/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/topsis/api.py < tools/data_analysis/ranking_and_selection/topsis/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/topsis/example.ipynb` in Jupyter and run all cells using the tool environment.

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
@misc{topsis,
  title = {TOPSIS},
  howpublished = {\url{https://github.com/kotbaton/pymcdm}}
}
```
