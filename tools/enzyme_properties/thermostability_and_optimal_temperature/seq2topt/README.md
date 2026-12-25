# Seq2Topt

![Seq2Topt Banner](assets/banner.jpg)

**Seq2Topt** is a lightweight, sequence-based deep-learning predictor of enzyme optimum catalytic temperature ($T_{\mathrm{opt}}$) and, via its companion Seq2Tm checkpoint, protein melting temperature ($T_m$) in degrees Celsius. Built on a compact 8M-parameter protein language model, it scales efficiently to large sequence libraries without requiring 3D structures or multiple sequence alignments.

Seq2Topt encodes each protein sequence (up to 1,022 residues) into 320-dimensional layer-6 residue embeddings $\mathbf{E} \in \mathbb{R}^{L \times 320}$ using `esm2_t6_8M_UR50D`, capturing evolutionary thermoadaptation signals at low compute cost. A multi-head convolutional attention module aggregates local sequence motifs across the chain, and four residual dense blocks regress the scalar temperature endpoint in degrees Celsius:

$$
\hat{T} = f_{\text{ResDense}}\!\left(\operatorname{MHConvAttn}(\mathbf{E})\right) \quad (^{\circ}\text{C})
$$

In enzyme discovery and engineering, Seq2Topt is used to screen enzyme orthologs and directed-evolution libraries for thermophilic or mesophilic catalytic optima and to prioritize thermally stable scaffolds prior to differential scanning fluorimetry (DSF) or DSC assays.

**In ZymeKit:** This wrapper executes pretrained Seq2Topt (`endpoint="topt"`) or Seq2Tm (`endpoint="tm"`) inference (`operation="predict"`) using ESM-2 8M embeddings and multi-attention residual 1D-CNN heads. It also supports offline scoring of paired temperature benchmark CSV exports (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run seq2topt --example
python zymekit.py run seq2topt --file tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/thermostability_and_optimal_temperature/seq2topt
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/SizheQiu/Seq2Topt
- https://doi.org/10.1093/bib/bbaf114

**License**: GNU GPL version 3

**Citation**:
```bibtex
@article{qiu2025seq2topt,
  author = {Qiu, S. and Hu, B. and Zhao, J. and Xu, W. and Yang, A.},
  title = {{Seq2Topt}: A Sequence-Based Deep Learning Predictor of Enzyme Optimal Temperature},
  journal = {Briefings in Bioinformatics},
  volume = {26},
  number = {2},
  year = {2025},
  doi = {10.1093/bib/bbaf114},
  url = {https://doi.org/10.1093/bib/bbaf114}
}
```
