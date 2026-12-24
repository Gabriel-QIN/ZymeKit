# ESP

## What It Does

Predict enzyme-substrate compatibility probabilities using Alexander Kroll's ESP pipeline (molecular GNN + task-specific 33-layer ESM-1b + XGBoost), or audit an exported ESP JSON report with `operation="inspect_report"`.

Score candidate enzyme-substrate pairs from amino-acid sequences and substrate SMILES/InChI strings (or local KEGG IDs), screen enzymes against a target substrate, or validate archived ESP JSON exports.

## How It Works

ESP combines a 100-dimensional pretrained molecular graph neural network (GNN) representation (70-node padded RDKit graph) with a 1,280-dimensional CLS embedding from a task-specific 33-layer ESM-1b encoder. The concatenated 1,380-dimensional feature vector is scored by a pretrained XGBoost classifier trained on enzyme-substrate pairs from the Kroll et al. (2023) Nature Communications study.

ESP concatenates the 100-D pretrained GNN substrate vector $\mathbf{s}_{\text{GNN}}$ with the 1,280-D fine-tuned ESM-1b CLS vector $\mathbf{e}_{\text{CLS}}$, and converts the XGBoost margin $z$ to an interaction probability via the logistic sigmoid:

$$
\mathbf{x} = [\mathbf{s}_{\text{GNN}};\, \mathbf{e}_{\text{CLS}}] \in \mathbb{R}^{1380}, \qquad
P(\text{interact} \mid \mathbf{x}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

**Upstream repository:** [https://github.com/AlexanderKroll/ESP_prediction_function](https://github.com/AlexanderKroll/ESP_prediction_function)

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

Run `esp` through the unified `zyme_tools` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zyme_tools
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/substrate_specificity/esp/examples/request.json").read_text()) if Path("tools/enzyme_properties/substrate_specificity/esp/examples/request.json").exists() else {}
result = zyme_tools.run("esp", **request)
```

```bash
# Unified CLI (from repository root)
python3 zyme_tools.py run esp --input tools/enzyme_properties/substrate_specificity/esp/examples/request.json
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
redistribution: The upstream MIT License carries a 2022 copyright notice for AlexanderKroll.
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
