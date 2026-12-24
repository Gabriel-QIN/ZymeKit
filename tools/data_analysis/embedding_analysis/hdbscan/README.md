# HDBSCAN

Cluster embedding vectors hierarchically by density using HDBSCAN, automatically detecting noise points.

## What It Does

HDBSCAN (Hierarchical Density-Based Spatial Clustering of Applications with Noise) discovers clusters of arbitrary shape and varying density without requiring the number of clusters $k$ to be specified in advance. It naturally separates sparse outlier points from cohesive groups, making it well suited for noisy biological embedding spaces.

In ZymeKit, the standalone API accepts a rectangular feature or embedding matrix and returns integer cluster labels (using `-1` for noise points) together with soft membership probabilities.

**Scientific use cases:**
- Discovering variable-density enzyme subfamilies from protein language model (PLM) embeddings.
- Isolating rare functional outliers or atypical folds that fall outside major sequence clusters.
- Segmenting large variant collections without guessing cluster counts ahead of time.

## How It Works

HDBSCAN first computes each point's core distance $\text{core}_k(x)$ to its $k$-th nearest neighbor and transforms pairwise distances into mutual reachability distances:

$$d_{\text{mreach-}k}(a, b) = \max\{\text{core}_k(a),\; \text{core}_k(b),\; d(a, b)\}$$

It then constructs a minimum spanning tree over this density-aware metric, condenses the resulting cluster hierarchy according to `min_cluster_size`, and extracts the most persistent flat clusters by excess of mass.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-hdbscan}`):

```bash
cd tools/data_analysis/embedding_analysis/hdbscan
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-hdbscan}"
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

request = json.loads(Path("tools/data_analysis/embedding_analysis/hdbscan/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("hdbscan", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run hdbscan --input tools/data_analysis/embedding_analysis/hdbscan/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/hdbscan/api.py < tools/data_analysis/embedding_analysis/hdbscan/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/hdbscan/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `min_cluster_size` | `integer` | No | `3` |  |
| `device` | `string` | No | `"cpu"` | Choose scikit-learn HDBSCAN on CPU or cuML HDBSCAN with a brute-force graph on CUDA. Choices: `cpu`, `cuda`, `auto`. |
| `min_samples` | `integer` | `null` | No | `null` | HDBSCAN.min_samples, the local density neighborhood count. Defaults to min_cluster_size. |
| `cluster_selection_method` | `string` | No | `"eom"` | HDBSCAN.cluster_selection_method, excess of mass or leaves of the condensed tree. Choices: `eom`, `leaf`. |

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
@misc{hdbscan,
  title = {HDBSCAN},
  howpublished = {\url{https://doi.org/10.1007/978-3-642-37456-2_14}}
}
```
