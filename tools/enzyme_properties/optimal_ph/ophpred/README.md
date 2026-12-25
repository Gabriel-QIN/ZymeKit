# OpHPred

![OpHPred Banner](assets/banner.jpg)

**OpHPred** (OptimalPh) is a sequence-based predictor of continuous enzyme optimal pH that combines pretrained ESM-2 protein language model embeddings with classical gradient-boosted, nearest-neighbor, and k-mer regressors. Reporting outputs from three distinct model families side by side helps distinguish consensus predictions from model disagreement across acidic, neutral, and alkaline regimes.

OpHPred computes mean-pooled layer-33 residue embeddings $\bar{\mathbf{e}} = \frac{1}{L}\sum_{i=1}^{L} \mathbf{e}_i \in \mathbb{R}^{1280}$ from `esm2_t33_650M_UR50D` (excluding BOS and EOS tokens) and feeds this vector into pretrained XGBoost and KNN regressors trained on curated optimum-pH data, while an independent k-mer frequency baseline scores the sequence directly. Following the published convention, the XGBoost regressor provides the primary continuous optimum pH estimate alongside all three model outputs:

$$
\widehat{\mathrm{pH}}_{\text{opt}} = f_{\text{XGB}}(\bar{\mathbf{e}})
$$

In enzyme discovery and engineering, OpHPred is used to predict continuous pH optima directly from sequence, compare XGBoost, KNN, and k-mer agreement across candidate variants, and triage enzymes suited to target acidic or alkaline reaction conditions.

**In ZymeKit:** This wrapper runs pretrained OpHPred inference (`operation="predict"`) on a single protein sequence using ESM-2 650M embeddings with the XGBoost, KNN, and k-mer regressors. It also reconciles archived OptimalPh JSON exports (`operation="inspect_report"`).

## Installation & Model Weights

Install the dependencies in [requirements.txt](requirements.txt) and set `OPHPRED_DATA` to the OphPred deployment directory containing `oph_pred.py`, `vendor/`, `plm/`, and `pretrained/`.

```bash
chmod +x install.sh
OPHPRED_DATA=/path/to/OphPred PYTHON_BIN=python3 bash install.sh --check
```

Set `OPHPRED_DATA` to a directory containing:

- `oph_pred.py` and vendored `vendor/esm` (`fair-esm==2.0.0`)
- `plm/esm2_t33_650M_UR50D.pt`
- `pretrained/model_xgboost`, `pretrained/model_knn`, and `pretrained/model_kmers`

The predictor is cached in-process keyed by `(root, device)`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run ophpred --example
python zymekit.py run ophpred --file tools/enzyme_properties/optimal_ph/ophpred/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/optimal_ph/ophpred
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run OphPred model inference ('predict') or reconcile an existing JSON export ('inspect_report'). |
| `sequence` | `string` | No | — | Single protein amino-acid sequence (up to 1,022 residues after whitespace removal). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for ESM-2 embedding inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export containing a predictions map. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute tolerance in pH units. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

ESM-2 650M runs on CPU or CUDA; CPU loading uses approximately 5.4 GiB RSS. Regressors run on CPU.

- Maximum input length is 1,022 residues; longer sequences raise a validation error.
- Vendored `fair-esm==2.0.0` is isolated from `esm==3.x`.
- Official weights are distributed under the PolyForm Noncommercial license.

- Ensure `OPHPRED_DATA` points to the full deployment directory with `oph_pred.py` and `vendor/`.
- Start a fresh Python process if another `esm` package was imported before OphPred.

## Sources & Citation

**Source**:
- https://github.com/i-Molecule/optimalPh
- https://doi.org/10.1021/acssynbio.4c00465

**License**: PolyForm-Noncommercial-1.0.0

**Citation**:
```bibtex
@article{zaretckii2024approaching,
  author = {Zaretckii, Mark and Buslaev, Pavel and Kozlovskii, Igor and Morozov, Alexander and Popov, Petr},
  title = {Approaching optimal {pH} enzyme prediction with large language models},
  journal = {ACS Synthetic Biology},
  volume = {13},
  number = {9},
  pages = {3013--3021},
  year = {2024},
  doi = {10.1021/acssynbio.4c00465},
  url = {https://doi.org/10.1021/acssynbio.4c00465}
}
```
