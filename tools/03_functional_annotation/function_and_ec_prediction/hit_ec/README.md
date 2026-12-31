# HitEC

![HitEC Banner](assets/banner.jpg)

**HitEC** (Hierarchical Interpretable Transformer for EC prediction) is a sequence-based deep-learning model that predicts Enzyme Commission (EC) numbers while explicitly respecting the four-level hierarchical structure of the EC taxonomy.

HitEC encodes an amino acid sequence with a 4-block, 1,024-dimensional Transformer encoder and fuses four hierarchical level-specific linear heads (dimensions `[7, 72, 268, 4255]`) with a global prediction head via weighted logit fusion ($\beta = 0.59$):

$$\mathbf{p} = \sigma\!\left(\beta\,\mathbf{g} + (1 - \beta)\,\mathbf{l}\right), \quad \beta = 0.59$$

where $\mathbf{g}$ denotes the global logits, $\mathbf{l} = [\mathbf{l}_1, \mathbf{l}_2, \mathbf{l}_3, \mathbf{l}_4]$ denotes the concatenated hierarchical logits, and $\sigma(\cdot)$ is the element-wise sigmoid.

In enzyme discovery and engineering, HitEC provides ranked four-digit EC predictions directly from sequence, supporting high-throughput enzyme annotation, thresholded score filtering, and cross-checking against contrastive or structure-based EC predictors.

**In ZymeKit:** This wrapper runs a standalone PyTorch forward pass of the HIT-EC v2.0.0 checkpoint on a single amino acid sequence up to 1,023 residues (`operation="predict"`, default) on CPU or CUDA to return ranked level-4 EC predictions, and also supports `operation="inspect_report"` to validate exported four-level trace reports.

## Installation & Model Weights

Run `./install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch` and `HIT_EC_DATA` pointing to the verified HIT-EC v2.0.0 asset directory.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-hit_ec"
./install.sh
conda activate "$TOOL_PREFIX"
export HIT_EC_DATA=/path/to/HIT-EC
python test_api.py
```

### Model Weights & Assets

Only PyTorch (`torch>=2.0`) and the Python standard library are required for inference. Set `HIT_EC_DATA` to a directory containing the four verified release files from [HIT-EC v2.0.0](https://github.com/datax-lab/HIT-EC/releases/tag/v2.0.0):

- `config/inference.json`
- `model/tokenizer.json`
- `model/ec_labels.json` (4,255 level-4 EC labels)
- `model/model.ckpt` (445,155,959 bytes)

All four files are SHA-256 verified before loading.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run hit_ec --example
python zymekit.py run hit_ec --file tools/functional_annotation/function_and_ec_prediction/hit_ec/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/hit_ec
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run HIT-EC v2.0.0 inference ('predict') or validate an existing trace ('inspect_report'). |
| `sequence` | `string` | No | `—` | Single amino-acid sequence (up to 1,023 residues after whitespace removal) using the 21-letter HIT-EC alphabet (20 standard amino acids plus X). |
| `top_k` | `integer` | No | `5` | Maximum number of ranked level-4 EC predictions to return. |
| `threshold` | `number | null` | No | `None` | Optional minimum raw sigmoid score filter applied within top_k. |
| `device` | `string` | No | `'cpu'` | Compute device for HIT-EC inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | `—` | For operation='inspect_report': a single notebook trace containing ordered L1 through L4 lines. |
| `require_complete` | `boolean` | No | `True` | For operation='inspect_report': require all four hierarchy levels. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** Model checkpoint is ~425 MB. Runs on both CPU and CUDA (tested on Linux x86-64 CPU and NVIDIA A100 GPU 0).

- Single-sequence inference only; maximum length is 1,023 residues.
- Accepts only the 21-letter HIT-EC tokenizer alphabet (`ACDEFGHIKLMNPQRSTVWYX`).
- Output `score` values are raw sigmoid scores on level-4 EC logits, not calibrated probabilities.
- Interpretation rollout and training are excluded.

**Troubleshooting:**

- `Set HIT_EC_DATA to the HIT-EC v2.0.0 asset directory`: configure `HIT_EC_DATA` or the `assets` field in `local.json`.
- `Checksum mismatch`: confirm the files come from the official HIT-EC v2.0.0 release.
- `Unsupported amino-acid symbols`: remove gap characters or non-standard letters outside the 21-letter alphabet.

## Sources & Citation

**Source**:
- https://github.com/datax-lab/HIT-EC
- https://doi.org/10.1038/s41467-026-68727-3

**Citation**:
```bibtex
@article{dumontet2026hitec,
  author = {Dumontet, Louis and Han, So-Ra and Lee, Jun Hyuck and Oh, Tae-Jin and Kang, Mingon},
  title = {Trustworthy prediction of enzyme commission numbers using a hierarchical interpretable transformer},
  journal = {Nature Communications},
  year = {2026},
  volume = {17},
  number = {1},
  pages = {1146},
  doi = {10.1038/s41467-026-68727-3}
}
```
