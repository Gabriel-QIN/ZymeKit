# HIT-EC

Predict level-4 EC numbers from a single protein sequence using HIT-EC v2.0.0 (hierarchical Transformer, max 1,023 residues), or inspect an exported trace with operation='inspect_report'. Upstream repository: <https://github.com/datax-lab/HIT-EC>.

## What It Does

Predict level-4 Enzyme Commission (EC) numbers from a single protein sequence using the official HIT-EC v2.0.0 hierarchical Transformer checkpoint, or validate an exported trace with `operation="inspect_report"`.

**Scientific use cases:**

Assign ranked candidate level-4 EC numbers to enzyme sequences up to 1,023 residues, filter predictions by a raw sigmoid score threshold, or audit legacy four-level HIT-EC trace exports.

- **Inputs:** `operation`, `sequence`, `top_k`, `threshold`, `device`, `report`, `require_complete`.

## How It Works

HIT-EC (Hierarchical Interpretable Transformer for EC prediction) fuses four hierarchical linear heads (dimensions `[7, 72, 268, 4255]`) with a global head (`beta=0.59`) over a 1024-dimensional, 4-block Transformer encoder trained on enzyme sequences. Given the sequence representation $\mathbf{h} \in \mathbb{R}^{1024}$, the global logits $\mathbf{g} = W_g \mathbf{h} + \mathbf{b}_g$ and the concatenated hierarchical level logits $\mathbf{l} = [\mathbf{l}_1, \mathbf{l}_2, \mathbf{l}_3, \mathbf{l}_4]$ are fused via:

$$\mathbf{p} = \sigma\!\left(\beta\,\mathbf{g} + (1 - \beta)\,\mathbf{l}\right), \quad \beta = 0.59$$

where $\sigma(\cdot)$ is the element-wise sigmoid. This package reimplements the inference-only forward pass directly in PyTorch without requiring `pytorch_lightning`, `sklearn`, or `keras_preprocessing`.

Official repository: https://github.com/datax-lab/HIT-EC

HIT-EC performs hierarchical EC number prediction by combining contrastive sequence representations across the four levels of the EC taxonomy.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("hit_ec", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run hit_ec --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/hit_ec
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/datax-lab/HIT-EC
```

### License

```yaml
data: Use authorized files only
reference: https://github.com/datax-lab/HIT-EC
scope: Standalone HIT-EC v2.0.0 inference and trace reader
upstream_software: MIT
weights: Official HIT-EC v2.0.0 release checkpoint (not redistributed in repo)
```

### Citation

```bibtex
@misc{hit_ec,
  title = {HIT-EC},
  howpublished = {\url{https://github.com/datax-lab/HIT-EC}}
}
```
