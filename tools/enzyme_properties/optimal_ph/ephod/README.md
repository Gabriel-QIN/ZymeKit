# EpHod

## What It Does

**EpHod** is a deep-learning method for predicting enzyme optimal catalytic pH (`pHopt`) directly from a single amino-acid sequence, without requiring 3D structures or experimental titration data. Trained on curated enzyme kinetics databases, it combines residue-level protein language model embeddings with attention-based and kernel regression heads to generalize across diverse enzyme families, making it well suited for discovering acidophilic or alkaliphilic biocatalysts and ranking engineered variants.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained EpHod inference using ESM-1v embeddings paired with the `RLATtr` and `SVR` regressors.
- `operation="inspect_report"`: reconciles archived EpHod CSV exports containing `RLATtr`, `SVR`, and `Ensemble` columns.

**Scientific use cases:**
- Ranking enzyme candidates by predicted optimal catalytic pH.
- Screening sequence libraries for acidic or alkaline biocatalysts.
- Reconciling archived EpHod CSV exports containing `RLATtr`, `SVR`, and `Ensemble` columns.

## How It Works

EpHod extracts layer-33 per-residue representations from the pretrained `esm1v_t33_650M_UR90S_1` protein language model, capturing evolutionary and physicochemical context across the active site and surface residues. Those representations are scored independently by a Residual Light Attention neural network (`RLATtr`)—which weights catalytically informative positions—and by a standardized support vector regressor (`SVR`) operating on global pooled features. Averaging the two complementary estimates yields the final `optimal_ph` prediction.

Given the ESM-1v layer-33 representation $\mathbf{E}$, the residual light attention head (`RLATtr`) and standardized `SVR` model produce independent estimates $\widehat{\mathrm{pH}}_{\text{RLATtr}}$ and $\widehat{\mathrm{pH}}_{\text{SVR}}$. The reported optimal pH is their arithmetic mean:

$$
\widehat{\mathrm{pH}}_{\text{opt}} = \frac{\widehat{\mathrm{pH}}_{\text{RLATtr}} + \widehat{\mathrm{pH}}_{\text{SVR}}}{2}
$$

**Original repository:** [https://github.com/jafetgado/EpHod](https://github.com/jafetgado/EpHod)

## Installation & Model Weights

Install runtime dependencies listed in [requirements.txt](requirements.txt) in an environment containing `fair-esm` 2.0.0 and PyTorch, then set `EPHOD_DATA` to the local EpHod model directory containing `weight/`.

```bash
chmod +x install.sh
EPHOD_DATA=/path/to/OneScience-Group--EpHod PYTHON_BIN=python3 bash install.sh --check
```

Set `EPHOD_DATA` to a directory containing:

- `weight/esm1v_t33_650M_UR90S_1.pt` (ESM-1v 650M backbone)
- `weight/ESM1v-RLATtr.pt` (Residual Light Attention head)
- `weight/ESM1v-SVR.pkl` (SVR regressor and standardization statistics)

Models are cached in-process keyed by `(root, device)`.

**Local environment (this machine):**
- Python interpreter: `/mnt/data2024/zhqin/miniforge3/envs/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/OneScience-Group--EpHod`

## Quickstart

Run `ephod` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/optimal_ph/ephod/examples/request.json").read_text()) if Path("tools/enzyme_properties/optimal_ph/ephod/examples/request.json").exists() else {}
result = zymekit.run("ephod", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run ephod --input tools/enzyme_properties/optimal_ph/ephod/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run EpHod model inference ('predict') or reconcile an existing CSV export ('inspect_report'). |
| `sequence` | `string` | No | — | Single protein amino-acid sequence (truncated to 1,022 residues for ESM-1v). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for EpHod inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': EpHod CSV text containing RLATtr, SVR, and Ensemble columns. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute tolerance in pH units. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference is supported for single sequences; a CUDA GPU is recommended for high-throughput screening and loads the 650M ESM-1v backbone with lower latency.

- Sequences longer than 1,022 residues are truncated to match the ESM-1v context limit.
- Non-canonical symbols (`B`, `J`, `O`, `U`, `Z`) are mapped to `X` before embedding.
- Requires `fair-esm` (not EvolutionaryScale `esm` 3.x).

- If `EPHOD_DATA` is unset or incomplete, `api.py` raises an explicit error listing the missing asset.
- If `call(..., device="cuda")` fails with unavailable CUDA, switch to `"cpu"` or `"auto"`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/jafetgado/EpHod
- https://github.com/jafetgado/EpHod/tree/e823cd2f1172258dc1e81cc00326e6975f22d10a
- https://github.com/jafetgado/EpHod/blob/e823cd2f1172258dc1e81cc00326e6975f22d10a/README.rst
- https://github.com/jafetgado/EpHod/blob/e823cd2f1172258dc1e81cc00326e6975f22d10a/LICENSE
- https://doi.org/10.5281/zenodo.15015124
- https://doi.org/10.1038/s42256-025-01026-6
```

### License

```yaml
data: unverified
redistribution: The repository publishes the MIT License with a 2023 copyright notice
  for Japheth Gado and the National Renewable Energy Laboratory. Retain the copyright
  and permission notices with copies. Review the external model, data deposit and
  dependencies under their own terms.
reference: https://github.com/jafetgado/EpHod/blob/e823cd2f1172258dc1e81cc00326e6975f22d10a/LICENSE
software: MIT
weights: unverified
```

### Citation

```bibtex
@misc{ephod,
  title = {{EpHod}},
  howpublished = {\url{https://github.com/jafetgado/EpHod/tree/e823cd2f1172258dc1e81cc00326e6975f22d10a}},
  note = {Software repository jafetgado/EpHod, revision e823cd2f1172258dc1e81cc00326e6975f22d10a}
}

@article{gado2025ephod,
  author = {Gado, J. E. and Knotts, M. and Shaw, A. Y. and others},
  title = {Machine learning prediction of enzyme optimum {pH}},
  journal = {Nature Machine Intelligence},
  year = {2025},
  doi = {10.1038/s42256-025-01026-6}
}
```
