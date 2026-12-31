# ESP

![ESP Banner](assets/banner.jpg)

**ESP** (Enzyme-Substrate Prediction) is a general machine-learning model that predicts whether an enzyme accepts a given small-molecule substrate directly from protein sequence and chemical structure. Trained on broad experimental enzyme–substrate pairs with chemically realistic negative sampling, it provides a sequence-based compatibility probability across diverse enzyme families.

ESP combines a 100-dimensional substrate vector $\mathbf{s}_{\text{GNN}}$ from a pretrained molecular graph neural network (operating on padded 70-node RDKit molecular graphs) with a 1,280-dimensional CLS embedding $\mathbf{e}_{\text{CLS}}$ from a task-specific 33-layer ESM-1b protein language model fine-tuned for enzyme–substrate recognition. A pretrained XGBoost classifier scores the fused 1,380-dimensional feature vector and converts its margin $z$ into an interaction probability via the logistic sigmoid:

$$
\mathbf{x} = [\mathbf{s}_{\text{GNN}};\, \mathbf{e}_{\text{CLS}}] \in \mathbb{R}^{1380}, \qquad
P(\text{interact} \mid \mathbf{x}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

In enzyme discovery and engineering, ESP is widely used to screen candidate enzymes against target small-molecule substrates prior to biochemical assays, annotate putative natural or promiscuous substrates for orphan sequences, and prioritize functional homologs.

**In ZymeKit:** This wrapper runs pretrained ESP inference (`operation="predict"`) on an amino-acid sequence and substrate SMILES, InChI, or local KEGG ID using the molecular GNN, fine-tuned ESM-1b encoder, and XGBoost classifier. It also supports offline auditing of archived ESP JSON prediction exports (`operation="inspect_report"`).

## Installation & Model Weights

Run `bash install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `numpy`, `torch`, `fair-esm`, `rdkit`, and `xgboost`, and `ESP_DATA` pointing to the `ESP_Kroll/data` directory.

```bash
export ESP_DATA=/path/to/ESP_Kroll/data
PYTHON_BIN=/path/to/python bash install.sh --check
python example.py
```

Set `ESP_DATA` to a directory containing the three official Kroll ESP assets:

- `GNN/Pytorch_GNN_with_pretraining`
- `saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl`
- `saved_models/xgboost/xgboost_model_production_mode_gnn_esm1b_ts.dat`

Required Python packages are listed in [requirements.txt](requirements.txt). No external repository checkout is required at inference time.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esp --example
python zymekit.py run esp --file tools/enzyme_properties/substrate_specificity/esp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/substrate_specificity/esp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained ESP inference ('predict') or audit an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (truncated to 1,022 residues for ESM-1b encoding). |
| `substrate` | `string` | No | — | Substrate SMILES, InChI, or local KEGG molecule ID (1-69 atoms). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for the ESM-1b encoder. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export with model 'ESP' and score_type 'substrate_probability'. |
| `check_lengths` | `boolean` | No | `true` | For operation='inspect_report': require positive encoded/original lengths and a truncation flag. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference works on standard Linux x86-64 hosts with sufficient RAM for the 2.6 GB ESM-1b checkpoint. A CUDA GPU accelerates ESM-1b encoding.

Molecules must contain 1-69 heavy atoms (70-node GNN padding limit). Protein sequences longer than 1,022 residues are truncated before ESM-1b encoding. KEGG molecule IDs require local `mol-files/<ID>.mol` files under `ESP_DATA`.

Ensure `ESP_DATA` points to the directory containing `GNN/` and `saved_models/`. On Linux systems where the system `libstdc++.so.6` is older than the Conda environment's RDKit/XGBoost builds, `api.py` automatically preloads `lib/libstdc++.so.6` from the active interpreter environment.

## Sources & Citation

**Source**:
- https://github.com/AlexanderKroll/ESP_prediction_function
- https://doi.org/10.1038/s41467-023-38347-2
- https://doi.org/10.5281/zenodo.8046233

**License**: MIT

**Citation**:
```bibtex
@article{kroll2023esp,
  author = {Kroll, Alexander and others},
  title = {A general model to predict small molecule substrates of enzymes based on machine and deep learning},
  journal = {Nature Communications},
  year = {2023},
  doi = {10.1038/s41467-023-38347-2},
  url = {https://doi.org/10.1038/s41467-023-38347-2}
}
```
