# EpHod

![EpHod Banner](assets/banner.jpg)

**EpHod** is a deep-learning method for predicting enzyme optimal catalytic pH (`pHopt`) directly from a single amino-acid sequence, without requiring 3D protein structures or experimental titration measurements. Trained on curated enzyme kinetics databases, it generalizes across diverse enzyme families to estimate continuous pH optima.

EpHod extracts layer-33 per-residue representations $\mathbf{E}$ from the pretrained `esm1v_t33_650M_UR90S_1` protein language model to capture evolutionary and physicochemical context across catalytic and surface residues. Those representations are scored independently by a Residual Light Attention neural network (`RLATtr`), which weights catalytically informative positions, and by a standardized support vector regressor (`SVR`) on global pooled features; their arithmetic mean yields the ensemble optimal pH:

$$
\widehat{\mathrm{pH}}_{\text{opt}} = \frac{\widehat{\mathrm{pH}}_{\text{RLATtr}} + \widehat{\mathrm{pH}}_{\text{SVR}}}{2}
$$

In enzyme discovery and engineering, EpHod is used to mine sequence libraries for acidophilic or alkaliphilic biocatalysts, rank engineered variants by predicted optimal catalytic pH, and match candidate enzymes to industrial process pH windows.

**In ZymeKit:** This wrapper runs pretrained EpHod inference (`operation="predict"`) from a single protein sequence using ESM-1v embeddings paired with the `RLATtr` and `SVR` regressors to return component and ensemble `optimal_ph` values. It also reconciles archived EpHod CSV exports containing `RLATtr`, `SVR`, and `Ensemble` columns (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run ephod --example
python zymekit.py run ephod --file tools/enzyme_properties/optimal_ph/ephod/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/optimal_ph/ephod
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/jafetgado/EpHod
- https://doi.org/10.1038/s42256-025-01026-6
- https://doi.org/10.5281/zenodo.15015124

**License**: MIT

**Citation**:
```bibtex
@article{gado2025ephod,
  author = {Gado, J. E. and Knotts, M. and Shaw, A. Y. and others},
  title = {Machine learning prediction of enzyme optimum {pH}},
  journal = {Nature Machine Intelligence},
  year = {2025},
  doi = {10.1038/s42256-025-01026-6},
  url = {https://doi.org/10.1038/s42256-025-01026-6}
}
```
