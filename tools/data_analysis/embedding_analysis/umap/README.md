# UMAP

Project high-dimensional embeddings into low dimensions while preserving local and global manifold structure.

## What It Does

UMAP (Uniform Manifold Approximation and Projection) is a non-linear manifold-learning method that projects high-dimensional embeddings into low dimensions while balancing local neighborhood fidelity with broader global structure. Compared with t-SNE, it typically scales better to larger datasets and preserves more interpretable inter-cluster relationships.

In ZymeKit, the standalone API accepts a feature or embedding matrix along with neighborhood size and distance settings, returning low-dimensional projected coordinates.

**Scientific use cases:**
- Mapping protein language model (PLM) spaces across homologous enzyme superfamilies.
- Tracking directed evolution trajectories and variant progression across design rounds.

## How It Works

UMAP models the high-dimensional data manifold as a fuzzy simplicial set representing weighted local neighbor graphs $p_{ij}$. It then optimizes low-dimensional coordinates $Y$ with edge weights $q_{ij} = (1 + a\|y_i - y_j\|_2^{2b})^{-1}$ by minimizing the fuzzy set cross-entropy:

$$C(P, Q) = \sum_{i \neq j} \left[ p_{ij} \log\frac{p_{ij}}{q_{ij}} + (1 - p_{ij}) \log\frac{1 - p_{ij}}{1 - q_{ij}} \right]$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-umap}`):

```bash
cd tools/data_analysis/embedding_analysis/umap
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-umap}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `umap-learn==0.6.0`.
- No external model weights, remote API keys, or network services are required at runtime.
- Optional CUDA 12 acceleration is configured via `requirements-cuda.txt` and `./install.sh --cuda` (check with `./install.sh --check-cuda`).

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/embedding_analysis/umap/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("umap", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run umap --input tools/data_analysis/embedding_analysis/umap/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/umap/api.py < tools/data_analysis/embedding_analysis/umap/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/umap/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `n_components` | `integer` | No | `2` |  |
| `n_neighbors` | `integer` | No | `5` |  |
| `seed` | `integer` | No | `42` | random_state for reproducible fitting. |
| `device` | `string` | No | `"cpu"` | Choose umap-learn on CPU or cuML UMAP with a brute-force neighbor graph on CUDA. Choices: `cpu`, `cuda`, `auto`. |
| `min_dist` | `number` | No | `0.1` | UMAP.min_dist, effective minimum distance between embedded observations. Must be no larger than spread. |
| `spread` | `number` | No | `1.0` | UMAP.spread, the layout distance scale used to fit the low-dimensional curve. |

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
- https://github.com/lmcinnes/umap
- https://docs.rapids.ai/api/cuml/stable/api/
```

### License

```yaml
data: unverified
installed_distributions:
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
  umap-learn:
    license: BSD
    version: 0.6.0
redistribution: Review original terms before distributing.
reference: https://github.com/lmcinnes/umap
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
optional_cuda_dependencies:
  cuml-cu12: Apache-2.0
  cupy-cuda12x: MIT
  cuda_libraries: Review the NVIDIA distribution terms for the installed release.
```

### Citation

```bibtex
@misc{umap,
  title = {UMAP},
  howpublished = {\url{https://doi.org/10.21105/joss.00861}}
}
```
