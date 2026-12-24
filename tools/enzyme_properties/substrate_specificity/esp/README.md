# ESP

## What It Does

**ESP** (Enzyme-Substrate Prediction, Kroll et al., *Nature Communications* 2023) is a widely benchmarked machine-learning model that predicts whether a given enzyme will accept a specific small-molecule substrate directly from protein sequence and chemical structure. Trained on broad experimental enzyme–substrate pairs with chemically realistic negative sampling, it achieves high generalization across diverse enzyme families and is commonly used for substrate screening, enzyme discovery, and functional annotation of orphan proteins.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): scores candidate enzyme–substrate pairs from amino-acid sequences and substrate SMILES/InChI strings (or local KEGG IDs) using the molecular GNN, fine-tuned ESM-1b encoder, and XGBoost classifier.
- `operation="inspect_report"`: audits archived ESP JSON prediction exports.

**Scientific use cases:**
- Screening candidate enzymes against a target small-molecule substrate prior to wet-lab assays.
- Annotating putative natural or promiscuous substrates for uncharacterized enzyme sequences.
- Validating archived ESP JSON exports for consistency.

## How It Works

ESP pairs a 100-dimensional substrate representation from a pretrained molecular graph neural network (GNN, operating on padded 70-node RDKit molecular graphs) with a 1,280-dimensional CLS embedding extracted from a task-specific 33-layer ESM-1b protein language model. Because the protein encoder is fine-tuned specifically for enzyme–substrate interaction recognition, the fused 1,380-dimensional representation captures active-site specificity cues alongside substrate chemistry. A pretrained XGBoost classifier scores the pair and outputs an interaction probability via the logistic sigmoid.

ESP concatenates the 100-D pretrained GNN substrate vector $\mathbf{s}_{\text{GNN}}$ with the 1,280-D fine-tuned ESM-1b CLS vector $\mathbf{e}_{\text{CLS}}$, and converts the XGBoost margin $z$ to an interaction probability via the logistic sigmoid:

$$
\mathbf{x} = [\mathbf{s}_{\text{GNN}};\, \mathbf{e}_{\text{CLS}}] \in \mathbb{R}^{1380}, \qquad
P(\text{interact} \mid \mathbf{x}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

**Original repository:** [https://github.com/AlexanderKroll/ESP_prediction_function](https://github.com/AlexanderKroll/ESP_prediction_function)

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

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/extended/ESP_Kroll/data`

## Quickstart

Run `esp` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/substrate_specificity/esp/examples/request.json").read_text()) if Path("tools/enzyme_properties/substrate_specificity/esp/examples/request.json").exists() else {}
result = zymekit.run("esp", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run esp --input tools/enzyme_properties/substrate_specificity/esp/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/AlexanderKroll/ESP_prediction_function
- https://github.com/AlexanderKroll/ESP_prediction_function/tree/e2080ca2e0f3a335062210c18ffe8b95f6d82dd2
- https://github.com/AlexanderKroll/ESP_prediction_function/blob/e2080ca2e0f3a335062210c18ffe8b95f6d82dd2/README.md
- https://github.com/AlexanderKroll/ESP_prediction_function/blob/e2080ca2e0f3a335062210c18ffe8b95f6d82dd2/LICENSE
- https://doi.org/10.1038/s41467-023-38347-2
```

### License

```yaml
data: unverified
redistribution: The original MIT License carries a 2022 copyright notice for AlexanderKroll.
  Retain the copyright and permission notices with copies. External datasets, model
  files and third-party dependencies need their own rights review.
reference: https://github.com/AlexanderKroll/ESP_prediction_function/blob/e2080ca2e0f3a335062210c18ffe8b95f6d82dd2/LICENSE
software: MIT
weights: unverified
```

### Citation

```bibtex
@misc{esp,
  title = {{ESP}},
  howpublished = {\url{https://github.com/AlexanderKroll/ESP_prediction_function/tree/e2080ca2e0f3a335062210c18ffe8b95f6d82dd2}},
  note = {Software repository AlexanderKroll/ESP\_prediction\_function, revision e2080ca2e0f3a335062210c18ffe8b95f6d82dd2}
}

@misc{esp_article,
  title = {A general model to predict small molecule substrates of enzymes based on machine and deep learning},
  doi = {10.1038/s41467-023-38347-2},
  howpublished = {\url{https://doi.org/10.1038/s41467-023-38347-2}}
}
```
