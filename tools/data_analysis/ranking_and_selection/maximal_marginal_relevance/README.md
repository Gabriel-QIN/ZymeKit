# Maximal Marginal Relevance (MMR)

Select a subset of candidates that balances relevance score against pairwise diversity.

## What It Does

Maximal Marginal Relevance (MMR) is a greedy subset-selection algorithm that balances candidate quality against pairwise diversity, preventing top-ranked shortlists from collapsing onto near-identical variants. It is especially useful when experimental screening budgets are small and covering distinct sequence or structural regions improves hit rates.

In ZymeKit, the standalone API accepts candidate relevance scores, feature vectors (or a precomputed similarity matrix), target selection size $k$, and trade-off parameter $\lambda$. It returns the selected candidate indices in greedy selection order.

**Scientific use cases:**
- Assembling diverse yet high-scoring enzyme mutant panels for wet-lab screening.
- Selecting representative candidates from densely clustered computational design pools.

## How It Works

Starting from the highest-scoring item, MMR iteratively picks the unselected candidate $i \notin S$ that maximizes the weighted combination of relevance and minimum dissimilarity to the already selected set $S$:

$$i^* = \arg\max_{i \notin S} \left[ \lambda \cdot \text{rel}(i) - (1 - \lambda) \max_{j \in S} \text{sim}(i, j) \right]$$

Higher $\lambda$ values emphasize raw score, while lower values enforce stronger diversity across the shortlist.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-maximal-marginal-relevance}`):

```bash
cd tools/data_analysis/ranking_and_selection/maximal_marginal_relevance
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-maximal-marginal-relevance}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `langchain-core==1.9.5`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("maximal_marginal_relevance", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run maximal_marginal_relevance --input tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/api.py < tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/ranking_and_selection/maximal_marginal_relevance/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — |  |
| `query` | `array[number]` | Yes | — |  |
| `k` | `integer` | Yes | — |  |
| `balance` | `number` | No | `0.5` |  |

| Output Field | Type | Description |
|---|---|---|
| `order` | `array[integer]` | Zero-based item indices |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/langchain-ai/langchain
- https://doi.org/10.1145/290941.291025
```

### License

```yaml
data: unverified
installed_distributions:
  langchain-core:
    license: MIT
    version: 1.9.5
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
redistribution: Review original terms before distributing.
reference: https://github.com/langchain-ai/langchain
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{maximal_marginal_relevance,
  title = {Maximal Marginal Relevance},
  howpublished = {\url{https://github.com/langchain-ai/langchain}}
}
```
