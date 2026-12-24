# PCA

Center a feature matrix and project observations onto orthogonal principal axes ordered by variance.

## What It Does

Principal Component Analysis (PCA) is a foundational linear dimensionality-reduction method that projects high-dimensional features onto orthogonal axes ordered by captured variance. Because it is deterministic, fast, and directly interpretable, it is routinely used as a first-pass diagnostic for embeddings, experimental assay tables, and physicochemical descriptors.

In ZymeKit, the standalone API accepts a rectangular feature or embedding matrix and returns low-dimensional projected coordinates together with the explained variance ratio of each principal component.

**Scientific use cases:**
- Exploratory visualization of protein language model (PLM) embeddings and sequence libraries.
- Denoising high-dimensional descriptors prior to clustering or regression modeling.
- Detecting batch effects or subgroup separation in enzyme screening datasets.

## How It Works

Given a mean-centered data matrix $\tilde{X} \in \mathbb{R}^{n \times d}$ with singular value decomposition $\tilde{X} = U \Sigma V^\top$, PCA projects observations onto the top-$k$ right singular vectors $V_k$ that maximize retained variance:

$$Z = \tilde{X} V_k, \qquad \text{explained variance ratio}_j = \frac{\sigma_j^2}{\sum_{m=1}^{\min(n,d)} \sigma_m^2}$$

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pca}`):

```bash
cd tools/data_analysis/embedding_analysis/pca
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pca}"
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

request = json.loads(Path("tools/data_analysis/embedding_analysis/pca/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("pca", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run pca --input tools/data_analysis/embedding_analysis/pca/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/pca/api.py < tools/data_analysis/embedding_analysis/pca/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/pca/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `n_components` | `integer` | No | `2` |  |
| `whiten` | `boolean` | No | `false` | PCA.whiten rescales projected axes. |
| `device` | `string` | No | `"cpu"` | Select scikit-learn for CPU or cuML PCA for CUDA. The full solver and whitening setting apply on both. Choices: `cpu`, `cuda`, `auto`. |

| Output Field | Type | Description |
|---|---|---|
| `coordinates` | `array[array]` | One projected vector per input row |
| `explained_variance_ratio` | `array[number]` | Fraction of variance per component |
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
@misc{pca,
  title = {PCA},
  howpublished = {\url{https://doi.org/10.1080/14786440109462720}}
}
```
