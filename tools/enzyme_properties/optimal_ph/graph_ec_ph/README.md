# GraphEC-pH

## What It Does

**GraphEC-pH** is a structure-aware geometric graph neural network that classifies enzymes into **acidic** (`pH < 5`), **neutral** (`5 <= pH <= 9`), or **alkaline** (`pH > 9`) optimum-pH regimes. By modeling the 3D spatial neighborhood around residues alongside evolutionary embeddings and secondary structure, it complements purely sequence-based pH regressors and provides calibrated five-fold ensemble probabilities for identifying extremophilic enzyme candidates.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs five-fold ensemble inference using backbone coordinates, ProtT5-XL-UniRef50 embeddings, and DSSP features.
- `operation="inspect_report"`: validates archived GraphEC-pH JSON exports for ensemble consistency.

**Scientific use cases:**
- Classifying enzymes into acidic, neutral, or alkaline optimum-pH regimes.
- Inspecting fold-level ensemble agreement and class probabilities before wet-lab assays.
- Validating archived GraphEC-pH exports via `operation="inspect_report"`.

## How It Works

GraphEC-pH represents each enzyme as a 3D residue contact graph in which edges connect residues whose backbone atoms lie within 15 Å, encoding spatial interactions that strongly influence active-site $\mathrm{p}K_a$ shifts and surface charge distribution. Node features combine ProtT5-XL-UniRef50 evolutionary embeddings with 9-dimensional DSSP secondary-structure descriptors, while message passing propagates local structural context across the fold. Softmax class probabilities from five trained fold checkpoints are averaged to produce robust three-class optimum-pH predictions rather than a single continuous pH estimate.

Edges connect residues whose backbone distance satisfies $d_{ij} \le 15\,\text{\AA}$. Five fold checkpoints produce class logits $\mathbf{z}^{(m)} \in \mathbb{R}^{3}$, which are converted via softmax and averaged:

$$
p_c = \frac{1}{5} \sum_{m=1}^{5} \frac{\exp(z_c^{(m)})}{\sum_{j=1}^{3} \exp(z_j^{(m)})}, \qquad c \in \{\text{acidic},\, \text{neutral},\, \text{alkaline}\}
$$

**Original repository:** [https://github.com/biomed-AI/GraphEC](https://github.com/biomed-AI/GraphEC)

![GraphEC architecture overview](https://github.com/YidongSong/GraphEC/assets/42714970/a4bbacbe-72d3-4884-9d94-7924f63a8aea)

## Installation & Model Weights

Install the dependencies in [requirements.txt](requirements.txt) and set `GRAPH_EC_PH_DATA` to the GraphEC-pH deployment directory containing `graphec_ph_predict.py`, `pretrained/`, `tools/mkdssp`, `model/`, `vendor/`, and `data/`.

```bash
chmod +x install.sh
GRAPH_EC_PH_DATA=/path/to/GraphEC-pH PYTHON_BIN=python3 bash install.sh --check
```

Set `GRAPH_EC_PH_DATA` to a directory containing:

- `graphec_ph_predict.py` and isolated `vendor/torch_cluster`
- `pretrained/fold0.ckpt` through `pretrained/fold4.ckpt`
- `tools/mkdssp`
- `data/example.pkl` and `data/official_features/`
- `model/esmfold_v1` and `model/prot_t5_xl_uniref50` (for fresh uncached sequences)

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/GraphEC-pH`

## Quickstart

Run `graph_ec_ph` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/optimal_ph/graph_ec_ph/examples/request.json").read_text()) if Path("tools/enzyme_properties/optimal_ph/graph_ec_ph/examples/request.json").exists() else {}
result = zymekit.run("graph_ec_ph", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run graph_ec_ph --input tools/enzyme_properties/optimal_ph/graph_ec_ph/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run GraphEC-pH inference ('predict') or validate an existing JSON export ('inspect_report'). |
| `sequence` | `string` | No | — | Single protein sequence containing only the 20 canonical amino acids. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for GraphEC-pH inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export containing predictions with class_probabilities and per_fold_probabilities. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute probability tolerance. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

Five-fold graph inference runs quickly on CPU or CUDA. Fresh feature generation for unseen sequences is GPU-intensive because it runs ESMFold and ProtT5-XL.

- Rejects non-canonical amino-acid letters.
- Outputs three-class probabilities only; does not predict a continuous optimum pH.
- DSSP (`mkdssp`) always runs on CPU.

- Ensure `GRAPH_EC_PH_DATA` points to the deployment directory containing all 5 checkpoints and `vendor/torch_cluster`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/biomed-AI/GraphEC
- https://github.com/biomed-AI/GraphEC/tree/1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3
- https://github.com/biomed-AI/GraphEC/blob/1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3/README.md
- https://github.com/biomed-AI/GraphEC/blob/1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3/LICENSE
- https://github.com/YidongSong/GraphEC/assets/42714970/a4bbacbe-72d3-4884-9d94-7924f63a8aea
```

### License

```yaml
data: unverified
redistribution: The repository contains the Apache License 2.0. Preserve its license
  and required notices, retain applicable attribution and identify modifications when
  distributing covered code. External figures, model files and datasets require separate
  review.
reference: https://github.com/biomed-AI/GraphEC/blob/1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3/LICENSE
software: Apache-2.0
weights: unverified
```

### Citation

```bibtex
@misc{graph_ec_ph,
  title = {{GraphEC_pH}},
  howpublished = {\url{https://github.com/biomed-AI/GraphEC/tree/1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3}},
  note = {Software repository biomed-AI/GraphEC, revision 1413229f8f5b9ad1e3ef7c66c3c23154ba954aa3}
}
```
