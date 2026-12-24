# OphPred (OptimalPh)

## What It Does

Predict enzyme optimal pH from a single protein sequence using the pretrained **OphPred** (**OptimalPh**) deployment (`esm2_t33_650M_UR50D` embeddings with official XGBoost, KNN, and k-mer regressors). Supports backward-compatible JSON export reconciliation via `operation="inspect_report"`.

- Predict continuous enzyme optimal pH estimates from sequence.
- Compare XGBoost, KNN, and k-mer estimates across candidate variants.
- Reconcile archived OptimalPh JSON exports with `operation="inspect_report"`.

## How It Works

OphPred computes mean-pooled layer-33 ESM-2 650M embeddings (excluding BOS/EOS) and passes the 1,280-dimensional vector to the official XGBoost and KNN regressors while evaluating the sequence-based k-mer baseline directly. Following the official README, `optimal_ph` reports the XGBoost regression estimate alongside all three individual outputs.

Mean-pooled ESM-2 layer-33 residue embeddings $\bar{\mathbf{e}} = \frac{1}{L}\sum_{i=1}^{L} \mathbf{e}_i \in \mathbb{R}^{1280}$ (excluding BOS/EOS tokens) feed the XGBoost and KNN regressors, with the XGBoost estimate reported as the primary optimum:

$$
\widehat{\mathrm{pH}}_{\text{opt}} = f_{\text{XGB}}(\bar{\mathbf{e}})
$$

**Upstream repository:** [https://github.com/i-Molecule/optimalPh](https://github.com/i-Molecule/optimalPh)

![OphPred pipeline overview](https://github.com/i-Molecule/optimalPh/blob/e838ee46589996240ecad2e3ebee11ab9bdd0b1e/pictures/img_pipeline.jpeg?raw=true)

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

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/OphPred`

## Quickstart

Run `ophpred` through the unified `zyme_tools` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zyme_tools
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/optimal_ph/ophpred/examples/request.json").read_text()) if Path("tools/enzyme_properties/optimal_ph/ophpred/examples/request.json").exists() else {}
result = zyme_tools.run("ophpred", **request)
```

```bash
# Unified CLI (from repository root)
python3 zyme_tools.py run ophpred --input tools/enzyme_properties/optimal_ph/ophpred/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/i-Molecule/optimalPh
- https://github.com/i-Molecule/optimalPh/tree/e838ee46589996240ecad2e3ebee11ab9bdd0b1e
- https://github.com/i-Molecule/optimalPh/blob/e838ee46589996240ecad2e3ebee11ab9bdd0b1e/README.md
- https://polyformproject.org/licenses/noncommercial/1.0.0
- https://doi.org/10.1021/acssynbio.4c00465
- https://github.com/i-Molecule/optimalPh/blob/e838ee46589996240ecad2e3ebee11ab9bdd0b1e/pictures/img_pipeline.jpeg
```

### License

```yaml
data: unverified
redistribution: The upstream README names PolyForm Noncommercial 1.0.0. Commercial
  use requires separate permission. Retain required notices and review the full terms
  for any permitted distribution. Verify model, data, figure and third-party rights
  separately.
reference: https://github.com/i-Molecule/optimalPh/blob/e838ee46589996240ecad2e3ebee11ab9bdd0b1e/README.md
software: PolyForm-Noncommercial-1.0.0
weights: unverified
```

### Citation

```bibtex
@misc{ophpred,
  title = {{OptimalPh (OphPred)}},
  howpublished = {\url{https://github.com/i-Molecule/optimalPh/tree/e838ee46589996240ecad2e3ebee11ab9bdd0b1e}},
  note = {Software repository i-Molecule/optimalPh, revision e838ee46589996240ecad2e3ebee11ab9bdd0b1e}
}

@article{zaretckii2024approaching,
  author = {Zaretckii, Mark and Buslaev, Pavel and Kozlovskii, Igor and Morozov, Alexander and Popov, Petr},
  title = {Approaching optimal {pH} enzyme prediction with large language models},
  journal = {ACS Synthetic Biology},
  volume = {13},
  number = {9},
  pages = {3013--3021},
  year = {2024},
  doi = {10.1021/acssynbio.4c00465}
}
```
