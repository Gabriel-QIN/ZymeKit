# t-SNE

Compute a non-linear 2D/3D embedding preserving local neighborhoods with t-distributed Stochastic Neighbor Embedding.

## What It Does

t-SNE (t-distributed Stochastic Neighbor Embedding) is a non-linear dimensionality-reduction method optimized to preserve local neighborhood relationships when embedding high-dimensional representations into two or three dimensions. Its heavy-tailed low-dimensional kernel helps separate tight local subclusters that linear projections such as PCA often overlap.

In ZymeKit, the standalone API accepts a numeric matrix together with perplexity and optimization parameters, returning low-dimensional embedding coordinates for visualization and qualitative analysis.

**Scientific use cases:**
- Visualizing fine-grained local clusters in protein language model embedding spaces.
- Inspecting immediate variant neighborhoods and comparing sequence–function groupings.

## How It Works

t-SNE converts pairwise distances in high-dimensional space into conditional Gaussian probabilities $p_{j|i}$ scaled by perplexity, and represents low-dimensional coordinates using a heavy-tailed Student-$t$ distribution $q_{ij}$. It optimizes the embedding coordinates $y_i$ to minimize the Kullback–Leibler divergence between the two distributions:

$$\text{KL}(P \| Q) = \sum_{i \neq j} p_{ij} \log \frac{p_{ij}}{q_{ij}}, \qquad q_{ij} = \frac{(1 + \|y_i - y_j\|_2^2)^{-1}}{\sum_{k \neq l}(1 + \|y_k - y_l\|_2^2)^{-1}}$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-tsne}`):

```bash
cd tools/data_analysis/embedding_analysis/tsne
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-tsne}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `scikit-learn==1.10.0`.
- No external model weights, remote API keys, or network services are required at runtime.
- Optional CUDA 12 acceleration is configured via `requirements-cuda.txt` and `./install.sh --cuda` (check with `./install.sh --check-cuda`).

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/embedding_analysis/tsne/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("tsne", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run tsne --input tools/data_analysis/embedding_analysis/tsne/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/tsne/api.py < tools/data_analysis/embedding_analysis/tsne/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/tsne/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `n_components` | `integer` | No | `2` |  |
| `perplexity` | `number` | No | `5` |  |
| `seed` | `integer` | No | `42` | random_state for reproducible fitting. |
| `device` | `string` | No | `"cpu"` | CUDA uses cuML t-SNE for two dimensions only. Auto uses CPU for a one- or three-dimensional result. Choices: `cpu`, `cuda`, `auto`. |
| `max_iter` | `integer` | No | `1000` | TSNE.max_iter, total iteration budget including 250 early exaggeration steps. |

| Output Field | Type | Description |
|---|---|---|
| `coordinates` | `array[array]` | One projected vector per input row |
| `device` | `string` | Execution device used for the numerical operation. |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies. If `device='cuda'` fails, verify the NVIDIA driver, visible GPUs, and CUDA environment with `./install.sh --check-cuda`; explicit CUDA requests never fall back to CPU.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/scikit-learn/scikit-learn
- https://docs.rapids.ai/api/cuml/stable/api/
```

### License

```yaml
data: unverified
installed_distributions:
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
  scikit-learn:
    license: BSD-3-Clause
    version: 1.10.0
redistribution: Review original terms before distributing.
reference: https://github.com/scikit-learn/scikit-learn
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
optional_cuda_dependencies:
  cuml-cu12: Apache-2.0
  cupy-cuda12x: MIT
  cuda_libraries: Review the NVIDIA distribution terms for the installed release.
```

### Citation

```bibtex
@misc{tsne,
  title = {t-SNE},
  howpublished = {\url{https://jmlr.org/papers/v9/vandermaaten08a.html}}
}
```
