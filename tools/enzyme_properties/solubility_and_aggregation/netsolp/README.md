# NetSolP

## What It Does

**NetSolP** (NetSolP-D) is a fast, sequence-based deep-learning predictor of *Escherichia coli* protein solubility and structural usability (likelihood of being both soluble and amenable to purification and structural studies). By distilling a large protein language model into compact quantized graphs, it delivers rapid, accurate expression triage across enzyme libraries without requiring a GPU or 3D structures.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs quantized distilled ESM-1b ONNX Runtime inference to estimate `solubility` and `usability` probabilities.
- `operation="inspect_report"`: performs offline verification of five-model ensemble averages in exported NetSolP CSV files.

**Scientific use cases:**
- Triaging candidate enzyme sequences for soluble expression in *E. coli*.
- Comparing usability scores across a designed mutant panel.
- Auditing archived five-model NetSolP CSV exports (`operation="inspect_report"`).

## How It Works

Recombinant overexpression in *Escherichia coli* frequently fails due to inclusion-body formation, making *in silico* solubility triage valuable before gene synthesis. NetSolP distills high-dimensional ESM-1b evolutionary representations into compact quantized ONNX Runtime neural models that preserve predictive accuracy while dramatically reducing inference latency. Each model head scores the sequence independently for two complementary targets—`solubility` and `usability`—returning calibrated probabilities in `[0, 1]`.

Each quantized ONNX ensemble head maps distilled ESM-1b features $\mathbf{e}$ to calibrated probabilities for solubility and structural usability:

$$
P(\text{target} \mid \mathbf{e}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

**Original repository:** [https://github.com/teevee112/NetSolP-1.0](https://github.com/teevee112/NetSolP-1.0)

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

**Local environment (this machine):**
- Python interpreter: `/mnt/data2024/zhqin/miniforge3/envs/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/NetSolP`

## Quickstart

Run `netsolp` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/solubility_and_aggregation/netsolp/examples/request.json").read_text()) if Path("tools/enzyme_properties/solubility_and_aggregation/netsolp/examples/request.json").exists() else {}
result = zymekit.run("netsolp", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run netsolp --input tools/enzyme_properties/solubility_and_aggregation/netsolp/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/teevee112/NetSolP-1.0
- https://github.com/teevee112/NetSolP-1.0/blob/2b46f418d240f09e143e497b100662d90f46f124/LICENSE
- https://doi.org/10.1093/bioinformatics/btab801
- https://github.com/TviNet/NetSolP-1.0
```

### License

```yaml
data: unverified
redistribution: The repository applies BSD-3-Clause to its code. Retain the copyright
  notice, conditions and disclaimer and respect the non-endorsement clause. Check
  model artifacts and the external vocabulary separately.
reference: https://github.com/teevee112/NetSolP-1.0/blob/2b46f418d240f09e143e497b100662d90f46f124/LICENSE
software: BSD-3-Clause
weights: unverified
```

### Citation

```bibtex
@misc{netsolp,
  title = {NetSolP},
  howpublished = {\url{https://github.com/TviNet/NetSolP-1.0}}
}
```
