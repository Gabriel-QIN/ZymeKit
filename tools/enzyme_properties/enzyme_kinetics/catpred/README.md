# CatPred

![CatPred Banner](assets/banner.jpg)

**CatPred** is a probabilistic deep-learning framework for predicting *in vitro* enzyme kinetic parameters—turnover number (`kcat`, s⁻¹), Michaelis constant (`km`, mM), and inhibition constant (`ki`, mM)—directly from protein sequence and substrate SMILES. Its distinguishing capability is calibrated uncertainty quantification via a ten-member ensemble, which separates experimental noise (aleatoric uncertainty) from out-of-distribution epistemic uncertainty.

CatPred couples layer-33 ESM-2 (650M) protein language model representations with directed message-passing neural network (Chemprop) molecular graphs to capture both evolutionary sequence context and substrate chemical topology. Each of the $M = 10$ ensemble members is trained with a mean-variance estimation (MVE) objective to predict a mean $\mu_m$ and variance $\sigma_m^2$ in $\log_{10}$ kinetic units, which are combined into a point estimate $\hat{k} = 10^{\hat{y}}$ and decomposed total variance $\sigma_{\text{total}}^{2} = \sigma_{\text{aleatoric}}^{2} + \sigma_{\text{epistemic}}^{2}$:

$$
\hat{y} = \frac{1}{M} \sum_{m=1}^{M} \mu_m, \qquad
\sigma_{\text{aleatoric}}^{2} = \frac{1}{M} \sum_{m=1}^{M} \sigma_m^2, \qquad
\sigma_{\text{epistemic}}^{2} = \frac{1}{M} \sum_{m=1}^{M} (\mu_m - \hat{y})^2
$$

In enzyme discovery and engineering, CatPred is used to screen enzyme variants for turnover number, substrate affinity, or inhibition, and to prioritize high-confidence candidates before experimental kinetics assays using its decomposed uncertainty estimates.

**In ZymeKit:** This wrapper runs pretrained CatPred 1.0.1 ten-member MVE ensemble inference for `kcat`, `km`, or `ki` from a protein sequence and substrate SMILES (`operation="predict"`), returning linear and $\log_{10}$ predictions with uncertainty estimates. It also supports zero-dependency numerical consistency auditing of exported CatPred `kcat` CSV reports (`operation="inspect_report"`).

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, and RDKit (e.g., `prediction-restored/bin/python3.11`) and `CATPRED_DATA` to the local CatPred model directory:

```bash
export PYTHON_BIN=/path/to/conda/envs/tool/bin/python3.11
export CATPRED_DATA=/path/to/model_weights
bash install.sh --check
```

Point `CATPRED_DATA` to a directory containing:

- `catpred_predict.py` (official wrapper importing vendored `fair-esm 2.0.0` and `catpred`)
- `plm/esm2_t33_650M_UR50D.pt`
- `resources/data/pretrained/production/{kcat,km,ki}/`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `CATPRED_DATA` can reference the full multi-directory bundle directly.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run catpred --example
python zymekit.py run catpred --file tools/enzyme_properties/enzyme_kinetics/catpred/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/enzyme_kinetics/catpred
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/maranasgroup/CatPred
- https://doi.org/10.1038/s41467-025-57215-9

**License**: MIT

**Citation**:
```bibtex
@article{boorla2025catpred,
  author = {Boorla, Veda Sheersh and Maranas, Costas D.},
  title = {{CatPred}: a comprehensive framework for deep learning in vitro enzyme kinetic parameters},
  journal = {Nature Communications},
  year = {2025},
  volume = {16},
  number = {2072},
  doi = {10.1038/s41467-025-57215-9},
  url = {https://doi.org/10.1038/s41467-025-57215-9}
}
```
