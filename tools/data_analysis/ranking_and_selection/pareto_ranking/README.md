# Pareto Ranking

Identify non-dominated Pareto fronts across multiple competing numeric objectives. Upstream repository: [Pareto Ranking](https://github.com/scipy/scipy).

## What It Does
- Accepts a matrix of candidates by objectives and optional maximize/minimize directions, returning Pareto front indices and non-dominated ordering. Used to shortlist enzyme designs where no single weighted scalarization captures the trade-off between stability, kinetics, and expression.

## How It Works
After multiplying minimization columns by $-1$, candidate $i$ dominates candidate $j$ ($i \succ j$) iff:

$$\forall m:\; f_m(i) \ge f_m(j) \quad \text{and} \quad \exists m:\; f_m(i) > f_m(j)$$

Peeling non-dominated layers assigns front index $0$ to the Pareto-optimal set, $1$ to the next layer, and so on.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pareto-ranking}`):

```bash
cd tools/data_analysis/ranking_and_selection/pareto_ranking
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pareto-ranking}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `pymoo==0.6.2`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/ranking_and_selection/pareto_ranking/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("pareto_ranking", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run pareto_ranking --input tools/data_analysis/ranking_and_selection/pareto_ranking/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/pareto_ranking/api.py < tools/data_analysis/ranking_and_selection/pareto_ranking/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/pareto_ranking/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — |  |
| `directions` | `array[integer]` | No | `null` |  |

| Output Field | Type | Description |
|---|---|---|
| `fronts` | `array[array]` | Non-dominated groups of row indices |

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
redistribution: Review upstream terms before distributing.
reference: https://github.com/anyoptimization/pymoo
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{pareto_ranking,
  title = {Pareto Ranking},
  howpublished = {\url{https://github.com/anyoptimization/pymoo}}
}
```
