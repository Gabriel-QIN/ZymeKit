# CatPred

Standalone pretrained inference wrapper and CSV report auditor for **CatPred 1.0.1** (enzyme kinetic parameter prediction: `kcat`, `km`, and `ki` with mean-variance-estimation uncertainty).

## What It Does

**CatPred** is a probabilistic deep-learning framework for predicting *in vitro* enzyme kinetic parameters—turnover number (`kcat`, s⁻¹), Michaelis constant (`km`, mM), and inhibition constant (`ki`, mM)—from protein sequence and substrate SMILES. Its core strength is calibrated uncertainty quantification via a ten-member mean-variance-estimation (MVE) ensemble, which distinguishes intrinsic experimental noise (aleatoric uncertainty) from lack of similarity to the training set (epistemic uncertainty) so researchers can prioritize high-confidence candidates before wet-lab assays.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained CatPred 1.0.1 ten-member MVE ensemble inference for `kcat`, `km`, or `ki`.
- `operation="inspect_report"`: performs a zero-dependency consistency audit of an exported CatPred `kcat` CSV.

**Scientific use cases:**
- Screening enzyme variants for predicted turnover number (`kcat`), substrate affinity (`km`), or inhibition (`ki`).
- Quantifying predictive uncertainty (epistemic vs. aleatoric) prior to experimental testing.
- Auditing exported CatPred CSV tables for numerical consistency between linear, log10, and uncertainty columns.

## How It Works

CatPred couples layer-33 ESM-2 (650M) protein language model representations with directed message-passing neural network (Chemprop) molecular graphs to capture both evolutionary sequence context and substrate chemical topology. Rather than outputting a single scalar, each of the ten ensemble members is trained with a mean-variance estimation (MVE) objective to emit both a mean and a variance in $\log_{10}$ kinetic units. Combining predictions across the ensemble separates data-driven aleatoric variance from model-disagreement epistemic variance, returning `prediction`, `prediction_log10`, and decomposed uncertainty estimates.

Each member $m \in \{1, \dots, M\}$ ($M = 10$) of the MVE ensemble predicts a mean $\mu_m$ and variance $\sigma_m^2$ in $\log_{10}$ kinetic units. The ensemble point estimate, aleatoric variance, epistemic variance, total variance, and back-transformed kinetic constant are:

$$
\hat{y} = \frac{1}{M} \sum_{m=1}^{M} \mu_m, \qquad
\sigma_{\text{aleatoric}}^{2} = \frac{1}{M} \sum_{m=1}^{M} \sigma_m^2, \qquad
\sigma_{\text{epistemic}}^{2} = \frac{1}{M} \sum_{m=1}^{M} (\mu_m - \hat{y})^2
$$

$$
\sigma_{\text{total}}^{2} = \sigma_{\text{aleatoric}}^{2} + \sigma_{\text{epistemic}}^{2}, \qquad
\hat{k} = 10^{\hat{y}}
$$

**Original repository:** [https://github.com/maranasgroup/CatPred](https://github.com/maranasgroup/CatPred)

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, and RDKit (e.g., `prediction-restored/bin/python3.11`) and `CATPRED_DATA` to the local CatPred model directory:

```bash
export PYTHON_BIN=/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11
export CATPRED_DATA=/data2026/public/ZymeScientist/models/active/CatPred
bash install.sh --check
```

Point `CATPRED_DATA` to a directory containing:

- `catpred_predict.py` (official wrapper importing vendored `fair-esm 2.0.0` and `catpred`)
- `plm/esm2_t33_650M_UR50D.pt`
- `resources/data/pretrained/production/{kcat,km,ki}/`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `CATPRED_DATA` can reference the full multi-directory bundle directly.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/CatPred`

## Quickstart

Run `catpred` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/enzyme_kinetics/catpred/examples/request.json").read_text()) if Path("tools/enzyme_properties/enzyme_kinetics/catpred/examples/request.json").exists() else {}
result = zymekit.run("catpred", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run catpred --input tools/enzyme_properties/enzyme_kinetics/catpred/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained CatPred 1.0.1 inference ('predict') or audit an exported CSV ('inspect_report'). |
| `sequence` | `string` | No | — | Enzyme amino-acid sequence (20 standard amino acids; whitespace and trailing '*' are removed). |
| `substrate_smiles` | `string` | No | — | Substrate (or dot-separated reaction substrates for kcat) SMILES string. |
| `task` | `kcat` \| `km` \| `ki` | No | `"kcat"` | Kinetic parameter to predict: turnover number ('kcat', s^-1), Michaelis constant ('km', mM), or inhibition constant ('ki', mM). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for CatPred inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': CatPred kcat CSV with log10kcat_max, Prediction_log10, Prediction_(s^(-1)), SD_total, SD_aleatoric, and SD_epistemic columns. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute tolerance in [0, 1] in log10 units. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

- CPU: works on any x86-64 machine with ~8 GB RAM (first call loads ESM-2 650M and the 10-member ensemble).
- GPU: optional NVIDIA GPU with CUDA support (~4 GB VRAM recommended for ESM-2 650M).

- Accepts only the 20 standard amino acids (whitespace and trailing `*` are stripped).
- For `kcat` and `km`, sequences longer than 2,047 residues are truncated by the official CatPred prefix rule.
- Predictions are data-driven estimates and should be validated experimentally.

- `Set CATPRED_DATA ...`: export `CATPRED_DATA` pointing to the local CatPred model directory.
- `GLIBCXX_3.4.31 not found`: `api.py` automatically preloads `$PREFIX/lib/libstdc++.so.6` via `ctypes.CDLL`; ensure the Conda environment's `lib/` directory is intact.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`, or verify `CUDA_VISIBLE_DEVICES`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/maranasgroup/CatPred
- https://github.com/maranasgroup/CatPred/tree/b314a28a84d388755237de90d9f336f951b291b3
- https://github.com/maranasgroup/CatPred/blob/b314a28a84d388755237de90d9f336f951b291b3/LICENSE
- https://github.com/maranasgroup/CatPred/blob/b314a28a84d388755237de90d9f336f951b291b3/LICENSE.txt
- https://doi.org/10.1038/s41467-025-57215-9
```

### License

```yaml
software: MIT
reference: https://github.com/maranasgroup/CatPred/blob/b314a28a84d388755237de90d9f336f951b291b3/LICENSE
weights: The original license paragraph addresses source code. Separate model distribution terms have not been confirmed.
data: Review the license of each training or benchmark collection independently.
redistribution: Retain both MIT notices. The copyright lines in LICENSE and LICENSE.txt differ.
additional_notice: https://github.com/maranasgroup/CatPred/blob/b314a28a84d388755237de90d9f336f951b291b3/LICENSE.txt
```

### Citation

```bibtex
@misc{catpred,
  title = {{CatPred}},
  author = {Boorla, Veda Sheersh and Maranas, Costas D.},
  howpublished = {\url{https://github.com/maranasgroup/CatPred/tree/b314a28a84d388755237de90d9f336f951b291b3}},
  note = {Source revision b314a28a84d388755237de90d9f336f951b291b3}
}

@article{catpred_paper,
  title = {{CatPred: a comprehensive framework for deep learning in vitro enzyme kinetic parameters}},
  author = {Boorla, Veda Sheersh and Maranas, Costas D.},
  journal = {Nature Communications},
  year = {2025},
  doi = {10.1038/s41467-025-57215-9},
  url = {https://doi.org/10.1038/s41467-025-57215-9}
}
```
