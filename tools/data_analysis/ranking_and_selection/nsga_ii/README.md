# NSGA-II Ranking

Rank multi-objective candidates using non-dominated sorting and crowding distance (NSGA-II).

## What It Does

NSGA-II (Non-dominated Sorting Genetic Algorithm II) ranking organizes candidates across multiple competing objectives by pairing Pareto dominance layers with crowding-distance tie-breaking. Rather than collapsing incompatible metrics into a single arbitrary sum, it promotes both optimality and broad coverage along each trade-off front.

In ZymeKit, the standalone API accepts a matrix of candidate objective values together with per-column optimization directions and returns Pareto front ranks, crowding distances, and a combined sorted ordering.

**Scientific use cases:**
- Prioritizing enzyme variants that balance competing properties such as catalytic activity, thermostability, and solubility.
- Preserving diverse trade-off solutions when exploring multi-objective design landscapes.

## How It Works

After aligning all objective columns to maximization, the algorithm partitions candidates into non-dominated fronts $F_1, F_2, \dots$ where $x$ dominates $y$ if $f_m(x) \ge f_m(y)$ for all $m$ with strict inequality for at least one objective. Within each front, ties are broken by normalized crowding distance so isolated boundary and spread-out trade-off points rank higher:

$$d_i = \sum_{m=1}^{M} \frac{f_m^{(i+1)} - f_m^{(i-1)}}{f_m^{\max} - f_m^{\min}}$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-nsga-ii}`):

```bash
cd tools/data_analysis/ranking_and_selection/nsga_ii
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-nsga-ii}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `pymoo==0.6.2`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/ranking_and_selection/nsga_ii/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("nsga_ii", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run nsga_ii --input tools/data_analysis/ranking_and_selection/nsga_ii/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/nsga_ii/api.py < tools/data_analysis/ranking_and_selection/nsga_ii/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/nsga_ii/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `problem` | `string` | Yes | — | Choices: `zdt1`, `zdt2`, `zdt3`, `linear`. |
| `coefficients` | `array[array]` | No | `null` |  |
| `seed` | `integer` | No | `1` |  |
| `population` | `integer` | No | `40` |  |
| `generations` | `integer` | No | `40` |  |

| Output Field | Type | Description |
|---|---|---|
| `objectives` | `array[array]` | Objective values for returned solutions |
| `solutions` | `array[array]` | Decision vectors |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/anyoptimization/pymoo
- https://doi.org/10.1109/4235.996017
```

### License

```yaml
data: unverified
installed_distributions:
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
  pymoo:
    license: Apache-2.0
    version: 0.6.2
redistribution: Review original terms before distributing.
reference: https://github.com/anyoptimization/pymoo
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{nsga_ii,
  title = {NSGA-II},
  howpublished = {\url{https://github.com/anyoptimization/pymoo}}
}
```
