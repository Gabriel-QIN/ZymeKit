# NetSolP

![NetSolP Banner](assets/banner.jpg)

**NetSolP** (NetSolP-D) is a fast, sequence-based deep-learning predictor of *Escherichia coli* protein solubility and structural usability—the likelihood that a protein is both soluble and amenable to purification and structural characterization. By distilling a large protein language model into compact quantized models, it enables rapid expression triage without requiring a GPU or 3D structures.

NetSolP distills high-dimensional ESM-1b evolutionary representations into quantized ONNX Runtime neural models that retain strong predictive accuracy at low inference latency. Each model head maps distilled sequence features $\mathbf{e}$ to calibrated probabilities in `[0, 1]` for two complementary endpoints, `solubility` and `usability`:

$$
P(\text{target} \mid \mathbf{e}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

In enzyme discovery and engineering, NetSolP is used to triage candidate enzyme sequences for soluble recombinant overexpression in *E. coli* before gene synthesis, compare predicted usability across designed mutant panels, and filter out sequences prone to inclusion-body formation.

**In ZymeKit:** This wrapper runs the quantized distilled ESM-1b NetSolP-D ONNX Runtime models (`operation="predict"`) to estimate `solubility` and `usability` probabilities from a single protein sequence. It also performs offline verification of five-model ensemble averages in exported NetSolP CSV files (`operation="inspect_report"`).

## Installation & Model Weights

Use a Python environment with `numpy` and `onnxruntime`:

```bash
bash install.sh --check
```

To install the Python requirements into an existing environment prefix:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

Set `NETSOLP_DATA` to a directory containing (directly or under `models/`):

- `Solubility_ESM1b_distilled_quantized.onnx`
- `Usability_ESM1b_distilled_quantized.onnx`

No PyTorch or `fair-esm` installation is required because the ESM-12 token alphabet is embedded in `api.py`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run netsolp --example
python zymekit.py run netsolp --file tools/enzyme_properties/solubility_and_aggregation/netsolp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/solubility_and_aggregation/netsolp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained NetSolP-D ONNX inference ('predict') or validate an exported CSV ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence for operation='predict'. Sequences longer than 1,022 residues are truncated. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Execution device for ONNX Runtime. Explicit 'cuda' requires CUDAExecutionProvider; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': NetSolP CSV containing predicted_<endpoint> and five model split columns. |
| `endpoint` | `solubility` \| `usability` | No | `"solubility"` | For operation='inspect_report': endpoint column to verify. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': maximum allowed deviation from the five-model arithmetic mean. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

Quantized CPU inference runs in ~3 seconds on a 76-residue sequence with ~2 GB RAM. GPU execution requires `onnxruntime-gpu` with `CUDAExecutionProvider` available.

- Sequences longer than 1,022 residues are truncated at the C-terminus.
- Small numeric differences (~0.01–0.02) may appear between CPU and CUDA quantized INT8 execution providers.
- Trained specifically on *E. coli* expression data; results may not generalize to eukaryotic hosts.

- `Set NETSOLP_DATA`: point `NETSOLP_DATA` to the directory holding the two `.onnx` files (or its parent containing `models/`).
- `Requested CUDAExecutionProvider is unavailable`: install `onnxruntime-gpu` or pass `device="cpu"`.

## Sources & Citation

**Source**:
- https://github.com/teevee112/NetSolP-1.0
- https://doi.org/10.1093/bioinformatics/btab801

**License**: BSD-3-Clause

**Citation**:
```bibtex
@article{thumuluri2022netsolp,
  author = {Thumuluri, Vineet and Martiny, Hannah-Marie and Almagro Armenteros, Jos{\'e} J. and Salomon, Jesper and Nielsen, Henrik and Johansen, Alexander Rosenberg},
  title = {{NetSolP}: predicting protein solubility in {Escherichia coli} using language models},
  journal = {Bioinformatics},
  volume = {38},
  number = {4},
  pages = {941--946},
  year = {2022},
  doi = {10.1093/bioinformatics/btab801},
  url = {https://doi.org/10.1093/bioinformatics/btab801}
}
```
