# FAISS

Perform exact or approximate nearest-neighbor search over dense embedding matrices using FAISS.

## What It Does

FAISS (Facebook AI Similarity Search) is a high-performance library for exact and approximate nearest-neighbor retrieval over dense high-dimensional vector collections. In protein and enzyme engineering, it scales similarity search over protein language model (PLM) embeddings to retrieve homologs, detect near-duplicate variants, and query large functional libraries efficiently.

In ZymeKit, the standalone API accepts a reference embedding matrix and a query matrix (along with optional index and distance-metric settings) and returns the top-$k$ neighbor indices and distances for each query row.

**Scientific use cases:**
- Retrieving nearest homologous enzyme embeddings from a reference database.
- Identifying sequence-space neighbors around active hits during directed evolution.
- Deduplicating large protein or variant libraries prior to screening.

## How It Works

FAISS builds a search index over reference vectors $X \in \mathbb{R}^{n \times d}$ and retrieves the $k$ closest vectors to each query $q \in \mathbb{R}^{d}$. Depending on the configured metric, it evaluates squared Euclidean (`L2`) distance:

$$d_{\text{L2}}(q, x_i) = \|q - x_i\|_2^2$$

or inner-product (`IP`) / cosine similarity (for L2-normalized embeddings):

$$s_{\text{cos}}(q, x_i) = \frac{q^\top x_i}{\|q\|_2 \|x_i\|_2}$$

Indexing accelerates repeated batch queries compared with ad hoc Python distance loops while preserving exact or configurable approximate recall.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-faiss}`):

```bash
cd tools/data_analysis/embedding_analysis/faiss
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-faiss}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `numpy==2.5.5`, `faiss-cpu==1.16.1`.
- No external model weights, remote API keys, or network services are required at runtime.
- Optional CUDA 12 acceleration is configured via `requirements-cuda.txt` and `./install.sh --cuda` (check with `./install.sh --check-cuda`).

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/embedding_analysis/faiss/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("faiss", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run faiss --input tools/data_analysis/embedding_analysis/faiss/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/embedding_analysis/faiss/api.py < tools/data_analysis/embedding_analysis/faiss/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/embedding_analysis/faiss/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `matrix` | `array[array]` | Yes | — | Rectangular finite numeric data, one observation per row. |
| `queries` | `array` | `null` | No | `null` |  |
| `k` | `integer` | No | `1` |  |
| `device` | `string` | No | `"cpu"` | Use IndexFlatL2 on CPU or GpuIndexFlatL2 on the first visible CUDA device. Choices: `cpu`, `cuda`, `auto`. |

| Output Field | Type | Description |
|---|---|---|
| `indices` | `array[array]` | Zero-based nearest neighbors |
| `squared_distances` | `array[array]` | Squared Euclidean distances by query |
| `device` | `string` | Execution device used for the numerical operation. |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies. If `device='cuda'` fails, verify the NVIDIA driver, visible GPUs, and CUDA environment with `./install.sh --check-cuda`; explicit CUDA requests never fall back to CPU.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/facebookresearch/faiss
- https://github.com/Di-Is/faiss-gpu-wheels
```

### License

```yaml
data: unverified
installed_distributions:
  faiss-cpu:
    license: MIT
    version: 1.16.1
  numpy:
    license: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
    version: 2.5.5
redistribution: Review original terms before distributing.
reference: https://github.com/facebookresearch/faiss
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
optional_cuda_dependencies:
  faiss-gpu-cu12: MIT (third-party wheel packaging)
  cuda_libraries: Review the NVIDIA distribution terms for the installed release.
```

### Citation

```bibtex
@misc{faiss,
  title = {FAISS},
  howpublished = {\url{https://doi.org/10.1109/TBDATA.2019.2921572}}
}
```
