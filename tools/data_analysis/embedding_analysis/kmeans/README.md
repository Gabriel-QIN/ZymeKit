# K-Means

Partition embedding vectors into $k$ clusters by minimizing within-cluster squared Euclidean distance. Upstream repository: [K-Means](https://github.com/scikit-learn/scikit-learn).

## What It Does
- Accepts a numeric matrix and cluster count `n_clusters` and returns per-row cluster assignments (plus inertia/centroids where configured). Used to select diverse enzyme library representatives, quantize PLM embeddings, and stratify large variant pools before experimental screening.

## How It Works
Alternates between assigning each point $x_i$ to its nearest centroid $\mu_c$ and updating centroids to cluster means to minimize the within-cluster sum of squares (WCSS):

$$\mathcal{J} = \sum_{c=1}^{k} \sum_{x_i \in C_c} \|x_i - \mu_c\|_2^2$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-kmeans}`):

```bash
cd tools/data_analysis/embedding_analysis/kmeans
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-kmeans}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `scikit-learn==1.10.0`.
- No external model weights, remote API keys, or network services are required at runtime.
- Optional CUDA 12 acceleration is configured via `requirements-cuda.txt` and `./install.sh --cuda` (check with `./install.sh --check-cuda`).

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/embedding_analysis/kmeans/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("kmeans", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run kmeans --input tools/data_analysis/embedding_analysis/kmeans/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/kmeans/api.py < tools/data_analysis/embedding_analysis/kmeans/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/kmeans/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `n_clusters` | `integer` | No | `2` |  |
| `seed` | `integer` | No | `42` | random_state for reproducible fitting. |
| `n_init` | `integer` | No | `10` | KMeans.n_init independent initializations. |
| `device` | `string` | No | `"cpu"` | Choose scikit-learn on CPU or cuML KMeans on CUDA. Both use k-means++ initialization. Choices: `cpu`, `cuda`, `auto`. |
| `max_iter` | `integer` | No | `300` | KMeans.max_iter, the maximum number of centroid updates per initialization. |
| `tol` | `number` | No | `0.0001` | KMeans.tol, the convergence tolerance used during fitting. |

| Output Field | Type | Description |
|---|---|---|
| `labels` | `array[integer]` | Cluster assignments by row |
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
redistribution: Review upstream terms before distributing.
reference: https://github.com/scikit-learn/scikit-learn
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
optional_cuda_dependencies:
  cuml-cu12: Apache-2.0
  cupy-cuda12x: MIT
  cuda_libraries: Review the NVIDIA distribution terms for the installed release.
```

### Citation

```bibtex
@misc{kmeans,
  title = {K-means},
  howpublished = {\url{https://doi.org/10.1109/TIT.1982.1056489}}
}
```
