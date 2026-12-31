# CLEAN

![CLEAN Banner](assets/banner.jpg)

**CLEAN** (Contrastive Learning-enabled Enzyme ANnotation) is a deep-learning framework for predicting Enzyme Commission (EC) numbers directly from protein amino acid sequences, including under-studied and promiscuous enzymes.

CLEAN embeds each query sequence with ESM-1b (`esm1b_t33_650M_UR50S`), projects the representation into a 128-dimensional contrastive metric space via a supervised-contrastive `LayerNormNet`, and computes Euclidean distances to precomputed EC cluster centroids $\boldsymbol{\mu}_c$:

$$d(\mathbf{z}, c) = \lVert \mathbf{z} - \boldsymbol{\mu}_c \rVert_2$$

Candidate EC labels are selected from the sorted nearest clusters using the maximum-separation rule, which chooses the prefix maximizing the gap between consecutive distances relative to the running mean separation.

In enzyme discovery and engineering, CLEAN assigns four-digit EC classifications to uncharacterized sequences, identifies promiscuous multi-functional catalysts, and helps prioritize candidate enzymes discovered in metagenomic datasets.

**In ZymeKit:** This wrapper runs local CLEAN `split100` inference on a single amino acid sequence up to 1,022 residues (`operation="predict"`, default) on CPU or CUDA to return maximum-separation EC calls and top-k nearest EC cluster distances, and also supports `operation="inspect_report"` to validate exported headerless CLEAN distance CSV files.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run clean --example
python zymekit.py run clean --file tools/functional_annotation/function_and_ec_prediction/clean/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/clean
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/tttianhao/CLEAN
- https://doi.org/10.1126/science.adf2465

**Citation**:
```bibtex
@article{yu2023clean,
  author = {Yu, Tianhao and Cui, Haiyang and Li, Jianan Canal and Luo, Yunan and Jiang, Guangde and Zhao, Huimin},
  title = {Enzyme function prediction using contrastive learning},
  journal = {Science},
  year = {2023},
  volume = {379},
  number = {6639},
  pages = {1358--1363},
  doi = {10.1126/science.adf2465}
}
```
