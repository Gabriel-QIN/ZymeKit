# Seq2Topt

## What It Does

**Seq2Topt** is a lightweight, sequence-based deep-learning predictor of enzyme optimum catalytic temperature ($T_{\mathrm{opt}}$) and, via its companion **Seq2Tm** checkpoint, protein melting temperature ($T_m$) in degrees Celsius. Because it builds on a compact 8M-parameter ESM-2 encoder, it scales efficiently to large ortholog or mutant libraries, helping researchers discover thermophilic biocatalysts and prioritize high-$T_m$ scaffolds prior to differential scanning fluorimetry (DSF) or DSC assays.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained Seq2Topt / Seq2Tm inference using ESM-2 (`esm2_t6_8M_UR50D`) embeddings and multi-attention residual 1D-CNN heads.
- `operation="inspect_report"`: scores historical temperature benchmark CSV exports offline.

**Scientific use cases:**
- Screening enzyme orthologs and variants for thermophilic or mesophilic optimum temperatures.
- Prioritizing high-$T_m$ scaffolds prior to differential scanning fluorimetry (DSF) or DSC assays.
- Scoring historical temperature benchmark CSV exports (`operation="inspect_report"`).

## How It Works

Thermal optima and melting temperatures determine both an enzyme's active operating window and its stability during expression, storage, and catalysis. Seq2Topt and Seq2Tm encode each sequence with the fast, compact 8M-parameter ESM-2 protein language model (layer-6 representations, 320 dimensions), capturing evolutionary thermoadaptation signals without heavy compute requirements. A multi-head convolutional attention module aggregates local sequence motifs across the chain, and four residual dense blocks regress the scalar temperature endpoint in degrees Celsius.

Multi-head convolutional attention aggregates local motif vectors from ESM-2 layer-6 embeddings $\mathbf{E} \in \mathbb{R}^{L \times 320}$, and four residual dense blocks regress the scalar temperature endpoint:

$$
\hat{T} = f_{\text{ResDense}}\!\left(\operatorname{MHConvAttn}(\mathbf{E})\right) \quad (^{\circ}\text{C})
$$

**Original repository:** [https://github.com/SizheQiu/Seq2Topt](https://github.com/SizheQiu/Seq2Topt)

## Installation & Model Weights

Use a Python environment with PyTorch and `fair-esm`:

```bash
bash install.sh --check
```

To install the Python requirements into an existing environment prefix:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

Set `SEQ2TOPT_DATA` to a directory containing:

- `esm/esm2_t6_8M_UR50D.pt`
- `model_topt_window.3_r2.0.57.pth` (for `endpoint="topt"`)
- `model_tm_window.3_r2.0.76.pth` (for `endpoint="tm"`)

**Local environment (this machine):**
- Python interpreter: `/mnt/data2024/zhqin/miniforge3/envs/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/Seq2Topt`

## Quickstart

Run `seq2topt` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/examples/request.json").read_text()) if Path("tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/examples/request.json").exists() else {}
result = zymekit.run("seq2topt", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run seq2topt --input tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained Seq2Topt/Seq2Tm inference ('predict') or score a benchmark CSV ('inspect_report'). |
| `sequence` | `string` | No | — | Single protein sequence (up to 1,022 residues after whitespace removal) for operation='predict'. |
| `endpoint` | `topt` \| `tm` | No | `"topt"` | Target temperature endpoint: 'topt' (optimum temperature, Seq2Topt) or 'tm' (melting temperature, Seq2Tm). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': CSV with matched measured and predicted temperature columns. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

Because the backbone is `esm2_t6_8M_UR50D`, inference runs in ~2 seconds on CPU and ~2–3 seconds on GPU with under 1 GB RAM/VRAM.

- Maximum sequence length is 1,022 residues (ESM-2 positional limit).
- Predictions are sequence-only estimates; buffer composition, cofactors, and oligomerization are not modeled.
- Do not pass `report` when `operation="predict"` or `sequence` when `operation="inspect_report"`.

- `Set SEQ2TOPT_DATA`: export `SEQ2TOPT_DATA` to the directory holding `esm/` and the `.pth` checkpoints.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`, or run on a CUDA-enabled worker.
- Unsupported amino-acid symbols: strip digits, gaps, and stop codons (`*`).

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/SizheQiu/Seq2Topt
- https://github.com/SizheQiu/Seq2Topt/tree/47536787aebbe52dc3361612d83cc0bde3aaa9d9
- https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/README.md
- https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/LICENSE
- https://doi.org/10.1093/bib/bbaf114
```

### License

```yaml
data: unverified
redistribution: The repository includes the GNU GPL version 3. Retain applicable notices
  and meet its corresponding-source obligations when distributing covered software.
  Check model artifacts, third-party software and each external dataset independently.
reference: https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/LICENSE
software: GNU GPL version 3
weights: unverified
```

### Citation

```bibtex
@misc{seq2topt,
  title = {{Seq2Topt}},
  howpublished = {\url{https://github.com/SizheQiu/Seq2Topt/tree/47536787aebbe52dc3361612d83cc0bde3aaa9d9}},
  note = {Software repository SizheQiu/Seq2Topt, revision 47536787aebbe52dc3361612d83cc0bde3aaa9d9}
}

@article{qiu2025seq2topt,
  author = {Qiu, S. and Hu, B. and Zhao, J. and Xu, W. and Yang, A.},
  title = {{Seq2Topt}: A Sequence-Based Deep Learning Predictor of Enzyme Optimal Temperature},
  journal = {Briefings in Bioinformatics},
  volume = {26},
  number = {2},
  year = {2025},
  doi = {10.1093/bib/bbaf114}
}
```
