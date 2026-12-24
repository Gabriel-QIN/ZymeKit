# TOPSIS

Rank multi-criteria alternatives by relative closeness to the positive and negative ideal solutions. Upstream repository: [TOPSIS](https://github.com/energyinpython/pymcdm).

## What It Does
- Accepts a decision matrix, nonnegative column weights, and objective directions (`1` maximize, `-1` minimize), returning ranked item indices and closeness scores. Used to rank enzyme variants across heterogeneous metrics such as $k_{\text{cat}}/K_m$, $T_m$, and predicted solubility.

## How It Works
Normalizes each criterion to $[0, 1]$, flips cost columns, applies normalized weights $w_j$ ($\sum_j w_j = 1$) to obtain weighted values $v_{ij}$, and computes closeness to the best ideal $v^+$ versus worst ideal $v^-$:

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

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/ranking_and_selection/topsis/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("topsis", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run topsis --input tools/data_analysis/ranking_and_selection/topsis/examples/request.json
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
redistribution: Review upstream terms before distributing.
reference: https://github.com/kotbaton/pymcdm
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{topsis,
  title = {TOPSIS},
  howpublished = {\url{https://github.com/kotbaton/pymcdm}}
}
```
