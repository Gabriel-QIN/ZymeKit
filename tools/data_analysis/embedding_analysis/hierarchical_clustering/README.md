# Hierarchical Clustering

Build an agglomerative clustering hierarchy over embedding vectors and assign flat cluster labels.

## What It Does

Agglomerative hierarchical clustering organizes observations into a nested tree of similarity groups, allowing researchers to inspect structure at multiple granularities before cutting the hierarchy into flat clusters. Unlike partitioning methods that assume fixed-radius balls, configurable linkage criteria accommodate both compact clusters and elongated family manifolds.

In ZymeKit, the standalone API accepts a numeric feature or embedding matrix together with linkage parameters and returns flat cluster assignments (and linkage metadata where supported).

**Scientific use cases:**
- Organizing homologous enzyme variant families into multi-scale similarity trees.
- Comparing functional motifs and sequence neighborhoods across different cluster-cut thresholds.

## How It Works

The algorithm initializes every observation $x_i$ as a singleton cluster and iteratively merges the closest pair $(A, B)$ according to the chosen linkage distance $D(A, B)$. For Ward linkage, merges minimize the increase in within-cluster variance:

$$D_{\text{Ward}}(A, B) = \frac{|A|\,|B|}{|A| + |B|} \|\mu_A - \mu_B\|_2^2$$

For average linkage, cluster proximity is defined as the mean pairwise distance $D(A, B) = \frac{1}{|A||B|} \sum_{a \in A, b \in B} d(a, b)$.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-hierarchical-clustering}`):

```bash
cd tools/data_analysis/embedding_analysis/hierarchical_clustering
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-hierarchical-clustering}"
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

request = json.loads(Path("tools/data_analysis/embedding_analysis/hierarchical_clustering/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("hierarchical_clustering", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run hierarchical_clustering --input tools/data_analysis/embedding_analysis/hierarchical_clustering/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/hierarchical_clustering/api.py < tools/data_analysis/embedding_analysis/hierarchical_clustering/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/hierarchical_clustering/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `n_clusters` | `integer` | No | `2` |  |
| `linkage` | `string` | No | `"ward"` | AgglomerativeClustering linkage Choices: `ward`, `complete`, `average`, `single`. |
| `device` | `string` | No | `"cpu"` | CUDA computes Euclidean distances with cuML, then SciPy performs linkage on the CPU. CPU uses scikit-learn. Choices: `cpu`, `cuda`, `auto`. |

| Output Field | Type | Description |
|---|---|---|
| `labels` | `array[integer]` | Cluster assignments by row |
| `device` | `string` | Device used for the pairwise distances. |
| `backend` | `string` | Libraries used for distance and linkage calculations. |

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
@misc{hierarchical_clustering,
  title = {Hierarchical Clustering},
  howpublished = {\url{https://doi.org/10.1080/01621459.1963.10500845}}
}
```
