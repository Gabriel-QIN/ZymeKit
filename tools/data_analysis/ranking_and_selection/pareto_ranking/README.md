# Pareto Ranking

Identify non-dominated Pareto fronts across multiple competing numeric objectives.

## What It Does

Pareto ranking identifies non-dominated solutions across multiple numeric objectives simultaneously, allowing scientists to inspect true trade-offs without choosing fixed weights in advance. It is a clean, assumption-free filter for protein engineering campaigns where improving one property—such as catalytic turnover—often comes at the expense of another, such as thermostability or expression.

In ZymeKit, the standalone API accepts a matrix of candidates by objectives along with optional maximize/minimize directions and returns Pareto front indices and the resulting layered ordering.

**Scientific use cases:**
- Shortlisting Pareto-optimal enzyme designs where no single scalarized score captures the trade-off between stability, kinetics, and expression.
- Peeling successive dominance layers to build tiered experimental screening pools.

## How It Works

After negating any minimization columns so all objectives align with maximization, candidate $i$ dominates candidate $j$ ($i \succ j$) if and only if:

$$\forall m:\; f_m(i) \ge f_m(j) \quad \text{and} \quad \exists m:\; f_m(i) > f_m(j)$$

Iteratively peeling non-dominated sets assigns front index $0$ to the Pareto-optimal frontier, $1$ to the next layer, and so on until every candidate is ranked.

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

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/ranking_and_selection/pareto_ranking/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("pareto_ranking", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run pareto_ranking --input tools/data_analysis/ranking_and_selection/pareto_ranking/examples/request.json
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
redistribution: Review original terms before distributing.
reference: https://github.com/anyoptimization/pymoo
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{pareto_ranking,
  title = {Pareto Ranking},
  howpublished = {\url{https://github.com/anyoptimization/pymoo}}
}
```
