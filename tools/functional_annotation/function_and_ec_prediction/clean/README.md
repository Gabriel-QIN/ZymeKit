# CLEAN

Predict EC numbers from a single protein sequence using CLEAN split100 (ESM-1b + LayerNormNet contrastive embeddings, max 1,022 residues), or validate an exported distance CSV with operation='inspect_report'. Upstream repository: <https://github.com/tttianhao/CLEAN>.

## What It Does

Predict Enzyme Commission (EC) numbers from a single protein sequence using the official CLEAN `split100` contrastive learning model (ESM-1b + LayerNormNet), or inspect an exported CLEAN distance CSV with `operation="inspect_report"`.

**Scientific use cases:**

Assign candidate EC numbers to enzyme sequences up to 1,022 residues, inspect top-k nearest EC clusters, or audit exported headerless CLEAN distance CSV files.

- **Inputs:** `operation`, `sequence`, `top_k`, `device`, `report`, `allow_empty`.

## How It Works

CLEAN embeds enzyme sequences with ESM-1b (`esm1b_t33_650M_UR50S`), projects them into a 128-dimensional contrastive space with `LayerNormNet`, computes Euclidean distances to precomputed EC cluster centers (`split100`), and calls one or more EC labels using the official maximum-separation rule. For a query embedding $\mathbf{z} = f_\theta(\mathbf{x}) \in \mathbb{R}^{128}$ and EC cluster centroid $\boldsymbol{\mu}_c$, the distance is:

$$d(\mathbf{z}, c) = \lVert \mathbf{z} - \boldsymbol{\mu}_c \rVert_2$$

Sorting distances in ascending order $d_{(1)} \le d_{(2)} \le \dots \le d_{(K)}$, the maximum-separation rule selects the prefix $1, \dots, k^*$ that maximizes the gap between consecutive distances relative to the running mean separation.

Official repository: https://github.com/tttianhao/CLEAN

CLEAN (Contrastive Learning-enabled Enzyme ANnotation) learns a metric space for EC numbers using a triplet/supervised-contrastive loss over ESM-1b representations, ranking candidate EC clusters by Euclidean distance:

$$d(\mathbf{z}, \boldsymbol{\mu}_c) = \|\mathbf{z} - \boldsymbol{\mu}_c\|_2$$

## Installation & Model Weights

Run `./install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch` and `CLEAN_DATA` pointing to the verified CLEAN bundle directory (containing `data/split100.csv`, `pretrained/split100.pth`, `pretrained/100.pt`, `esm/esm1b_t33_650M_UR50S.pt`, and `vendor/esm` for fair-esm 2.x compatibility when `esm` 3.x is installed).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-clean"
./install.sh
conda activate "$TOOL_PREFIX"
export CLEAN_DATA=/path/to/CLEAN
python test_api.py
```

### Model Weights & Assets

Only PyTorch (`torch>=2.0`) and the Python standard library are required in addition to the local `CLEAN_DATA` bundle from [tttianhao/CLEAN](https://github.com/tttianhao/CLEAN):

- `data/split100.csv`
- `pretrained/split100.pth`
- `pretrained/100.pt`
- `esm/esm1b_t33_650M_UR50S.pt`
- `vendor/esm/` (fair-esm 2.0.0 compatibility copy)

The three core `split100` files are SHA-256 verified before loading.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("clean", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run clean --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/clean
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run CLEAN split100 inference ('predict') or validate an existing CSV ('inspect_report'). |
| `sequence` | `string` | No | `—` | Single amino-acid sequence (up to 1,022 residues after whitespace removal; ACDEFGHIKLMNPQRSTVWYBXZUO). |
| `top_k` | `integer` | No | `10` | Number of nearest EC clusters to return in ranked_predictions. |
| `device` | `string` | No | `'cpu'` | Compute device for ESM-1b and CLEAN projection. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | `—` | For operation='inspect_report': headerless CLEAN distance CSV. |
| `allow_empty` | `boolean` | No | `True` | For operation='inspect_report': keep rows without annotations. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** ESM-1b weights are ~7.8 GB. Runs on CPU and CUDA (tested on Linux x86-64 CPU and NVIDIA A100 GPU 0).

- Single-sequence inference only; maximum length is 1,022 residues.
- Distances are raw Euclidean distances in embedding space, not calibrated probabilities.
- Uses the official `split100` checkpoint; GMM confidence and `split70` are not exposed by default.

**Troubleshooting:**

- `Set CLEAN_DATA`: configure `CLEAN_DATA` or the `assets` field in `local.json`.
- `CLEAN requires fair-esm 2.x`: ensure `CLEAN_DATA/vendor/esm` contains fair-esm 2.0.0.
- `Checksum mismatch`: verify `split100.csv`, `split100.pth`, and `100.pt` match the official release.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/tttianhao/CLEAN
- https://doi.org/10.1126/science.adf2465
```

### License

```yaml
data: Use authorized files only
reference: https://github.com/tttianhao/CLEAN
scope: Standalone CLEAN split100 inference and CSV reader
upstream_software: Non-exclusive research license (see upstream LICENSE)
weights: Official CLEAN split100 and ESM-1b checkpoints (not redistributed in repo)
```

### Citation

```bibtex
@misc{clean,
  title = {CLEAN},
  howpublished = {\url{https://github.com/tttianhao/CLEAN}}
}
```
