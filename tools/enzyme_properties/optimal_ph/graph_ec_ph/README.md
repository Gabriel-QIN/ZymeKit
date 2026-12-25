# GraphEC-pH

![GraphEC-pH Banner](assets/banner.jpg)

**GraphEC-pH** is a structure-aware geometric graph neural network from the GraphEC framework that classifies enzymes into acidic (`pH < 5`), neutral (`5 <= pH <= 9`), or alkaline (`pH > 9`) optimum-pH regimes. By modeling 3D spatial residue neighborhoods alongside evolutionary embeddings and secondary structure, it complements sequence-only pH regressors with calibrated five-fold ensemble probabilities.

GraphEC-pH constructs a 3D residue contact graph from ESMFold-predicted backbone structures with edges connecting residues within $d_{ij} \le 15\,\text{\AA}$, capturing spatial interactions linked to active-site $\mathrm{p}K_a$ shifts and surface charge distribution. Node features combine ProtT5-XL-UniRef50 evolutionary embeddings with 9-dimensional DSSP secondary-structure descriptors, and five trained fold checkpoints output class logits $\mathbf{z}^{(m)} \in \mathbb{R}^{3}$ whose softmax probabilities are averaged across the ensemble:

$$
p_c = \frac{1}{5} \sum_{m=1}^{5} \frac{\exp(z_c^{(m)})}{\sum_{j=1}^{3} \exp(z_j^{(m)})}, \qquad c \in \{\text{acidic},\, \text{neutral},\, \text{alkaline}\}
$$

In enzyme discovery and engineering, GraphEC-pH is used to classify candidate enzymes into acidic, neutral, or alkaline operating regimes, inspect fold-level ensemble agreement before wet-lab screening, and identify extremophilic biocatalysts.

**In ZymeKit:** This wrapper runs five-fold GraphEC-pH ensemble inference (`operation="predict"`) from a canonical amino-acid sequence using ESMFold backbone coordinates, ProtT5-XL-UniRef50 embeddings, and DSSP features. It also validates archived GraphEC-pH JSON exports for ensemble probability consistency (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run graph_ec_ph --example
python zymekit.py run graph_ec_ph --file tools/enzyme_properties/optimal_ph/graph_ec_ph/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/optimal_ph/graph_ec_ph
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/biomed-AI/GraphEC

**License**: Apache-2.0

**Citation**:
```bibtex
@misc{graph_ec_ph,
  title = {{GraphEC}: geometric graph learning for enzyme function and optimum {pH} prediction},
  howpublished = {\url{https://github.com/biomed-AI/GraphEC}}
}
```
