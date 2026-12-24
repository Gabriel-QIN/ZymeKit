# PLM-Sol

## What It Does

**PLM-Sol** is a sequence-based deep-learning classifier that predicts binary *E. coli* protein solubility (`soluble` vs `insoluble`) from a single amino-acid sequence. By pairing rich ProtT5-XL-UniRef50 residue embeddings with both recurrent and multi-scale convolutional layers, it captures both global sequence context and short local aggregation motifs, providing an effective second opinion alongside ESM-based solubility predictors when screening enzyme candidates.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs frozen `Rostlab/prot_t5_xl_uniref50` embedding extraction followed by the `biLSTM_TextCNN` classifier.
- `operation="inspect_report"`: audits exported PLM_Sol JSON reports for threshold consistency.

**Scientific use cases:**
- Screening enzyme candidates and variants for soluble expression in *E. coli*.
- Complementing distilled ESM-1b models (e.g., NetSolP-D) with a ProtT5-XL-based classifier.
- Auditing exported PLM_Sol JSON reports for threshold consistency (`operation="inspect_report"`).

## How It Works

PLM-Sol starts by computing frozen 1,024-dimensional per-residue representations with ProtT5-XL-UniRef50, preserving evolutionary and physicochemical information at every sequence position. Those representations flow through a bidirectional LSTM (256 units per direction) to model long-range sequence dependencies and then into three parallel 1D TextCNN branches (kernel sizes 9, 6, and 3; 512 channels each) designed to detect local soluble or hydrophobic motifs of varying length. Global max-pooling aggregates the strongest motif signals across the chain before a linear layer and sigmoid activation output the solubility probability.

Frozen ProtT5-XL-UniRef50 embeddings $\mathbf{E} \in \mathbb{R}^{L \times 1024}$ pass through a BiLSTM and three parallel TextCNN branches ($k \in \{9, 6, 3\}$). The max-pooled concatenation $\mathbf{h}$ is mapped to a solubility probability via the sigmoid function:

$$
P(\text{soluble} \mid \mathbf{E}) = \sigma\!\left(\mathbf{w}^{\top} \mathbf{h} + b\right) = \frac{1}{1 + e^{-(\mathbf{w}^{\top} \mathbf{h} + b)}}
$$

**Original repository:** [https://github.com/Violet969/PLM_Sol](https://github.com/Violet969/PLM_Sol)

![PLM-Sol architecture overview](assets/PLM_Sol_arch.png)

## Installation & Model Weights

Use a Python environment with PyTorch, `transformers`, and `sentencepiece`:

```bash
bash install.sh --check
```

To install the Python requirements into an existing environment prefix:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

Set `PLM_SOL_DATA` to a directory containing `pretrained/model_param.t7`. ProtT5-XL-UniRef50 weights are resolved from `PROTT5_DATA` if set, otherwise `PLM_SOL_DATA/model/prot_t5_xl_uniref50`, otherwise `PLM_SOL_DATA/prot_t5_xl_uniref50`, otherwise sibling `Rostlab--prot_t5_xl_uniref50`.

**Local environment (this machine):**
- Python interpreter: `/mnt/data2024/zhqin/miniforge3/envs/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/PLM-Sol`

## Quickstart

Run `plm_sol` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/solubility_and_aggregation/plm_sol/examples/request.json").read_text()) if Path("tools/enzyme_properties/solubility_and_aggregation/plm_sol/examples/request.json").exists() else {}
result = zymekit.run("plm_sol", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run plm_sol --input tools/enzyme_properties/solubility_and_aggregation/plm_sol/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained PLM-Sol inference ('predict') or validate an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (at least 9 residues; U/Z/O/B are mapped to X) for operation='predict'. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for PLM-Sol inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': exported PLM_Sol JSON containing a predictions object. |
| `require_common_threshold` | `boolean` | No | `true` | For operation='inspect_report': require all records to share a single decision_threshold. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

ProtT5-XL-UniRef50 is ~11 GB on disk. GPU execution uses fp16 for the encoder and is recommended for longer sequences or repeated batches. CPU execution uses fp32 and requires ~16 GB free RAM.

- Minimum sequence length is 9 residues because the largest TextCNN kernel has width 9.
- Trained on *E. coli* solubility datasets; results reflect that expression host.
- Encoder embeddings are rounded through fp16 to match the official bio-embeddings preprocessing format; minor CPU/CUDA numerical differences can occur.

- `Set PLM_SOL_DATA`: export `PLM_SOL_DATA` to the directory containing `pretrained/model_param.t7`.
- `Missing local ProtT5-XL-UniRef50 weights`: set `PROTT5_DATA` or link `model/prot_t5_xl_uniref50`.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/Violet969/PLM_Sol
- https://github.com/Violet969/PLM_Sol/blob/697eb6699d4f7fa66129ec36f8575e8c921070c0/LICENSE
- https://doi.org/10.1093/bib/bbae404
documentation_images:
- source: https://github.com/Violet969/PLM_Sol/blob/697eb6699d4f7fa66129ec36f8575e8c921070c0/PLM_Sol_arch.png
  file: assets/PLM_Sol_arch.png
  sha256: 5098c7b34a9e368cd239f601f0d4f7b9a56c45d6b0e30da79ac1779e07882200
```

### License

```yaml
data: unverified
redistribution: The original software uses the MIT License. Retain the copyright and permission notice in copies. Check separate terms for externally
  published models and benchmark data.
reference: https://github.com/Violet969/PLM_Sol/blob/697eb6699d4f7fa66129ec36f8575e8c921070c0/LICENSE
software: MIT
weights: unverified
artwork: Unmodified project documentation from the pinned MIT repository. Keep assets/LICENSE.txt with copies. 
  SHA-256 of each file.
```

### Citation

```bibtex
@misc{plm_sol,
  title = {PLM_Sol},
  howpublished = {\url{https://github.com/Violet969/PLM_Sol}}
}
```
