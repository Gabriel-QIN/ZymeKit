# CataPro

Standalone pretrained inference wrapper and JSON report auditor for **CataPro** (10-fold ensemble enzyme kinetic parameter prediction: `kcat`, `km`, and `kcat_over_km`).

## What It Does

**CataPro** is a deep-learning framework for predicting enzyme kinetic parameters directly from amino-acid sequences and substrate structures without requiring 3D crystal structures. By combining pretrained protein and molecular language models in a 10-fold ensemble, it provides robust estimates of turnover number (`kcat`, s⁻¹), Michaelis constant (`km`, mM), and catalytic efficiency (`kcat_over_km`, s⁻¹ mM⁻¹) along with fold-to-fold dispersion to flag uncertain predictions during enzyme screening and metabolic engineering.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained 10-fold ensemble inference using ProtT5-XL-UniRef50 protein embeddings, MolT5-base SMILES embeddings, and RDKit MACCS fingerprints.
- `operation="inspect_report"`: performs a zero-dependency audit of archived CataPro JSON exports to verify ensemble size and mean consistency.

**Scientific use cases:**
- Predicting enzyme turnover number (`kcat`, s⁻¹), Michaelis constant (`km`, mM), and catalytic efficiency (`kcat_over_km`, s⁻¹ mM⁻¹).
- Measuring fold-to-fold ensemble dispersion across the 10-fold predictions to gauge prediction stability.
- Auditing exported CataPro JSON reports for mean and ensemble completeness errors.

## How It Works

CataPro represents each enzyme sequence with mean-pooled ProtT5-XL-UniRef50 residue embeddings and encodes each substrate by concatenating a MolT5-base SMILES embedding with a 167-bit RDKit MACCS structural fingerprint. Fusing pretrained language representations with explicit substructure keys allows the model to generalize across both diverse protein families and varied small-molecule scaffolds. For each kinetic endpoint (`kcat`, `km`, `kcat_over_km`), 10 fold-specific neural networks score the fused vector independently, and their $\log_{10}$ predictions are averaged and back-transformed to linear units.

For each endpoint $p \in \{k_{\text{cat}},\, K_m,\, k_{\text{cat}}/K_m\}$, 10 fold-specific neural networks $f_{p,m}$ score the fused ProtT5, MolT5, and 167-bit MACCS representation $\mathbf{x}$. The ensemble prediction in $\log_{10}$ units and linear scale is:

$$
\hat{y}_p = \frac{1}{10} \sum_{m=1}^{10} f_{p,m}(\mathbf{x}), \qquad \hat{v}_p = 10^{\hat{y}_p}
$$

**Original repository:** [https://github.com/zchwang/CataPro](https://github.com/zchwang/CataPro)

![CataPro architecture overview](assets/catapro.png)

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, RDKit, and Transformers (e.g., `prediction-restored/bin/python3.11`) and `CATAPRO_DATA` to the local CataPro model directory:

```bash
export PYTHON_BIN=/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11
export CATAPRO_DATA=/data2026/public/ZymeScientist/models/active/CataPro
bash install.sh --check
```

Point `CATAPRO_DATA` to a directory containing:

- `catapro_predict.py`
- `official/inference/{model.py,act_model.py}`
- `official/models/{kcat_models,Km_models,act_models}/` (10 fold checkpoints each)
- `model/prot_t5_xl_uniref50/` and `model/molt5-base-smiles2caption/`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `CATAPRO_DATA` can reference the full multi-directory bundle directly.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/CataPro`

## Quickstart

Run `catapro` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/enzyme_kinetics/catapro/examples/request.json").read_text()) if Path("tools/enzyme_properties/enzyme_kinetics/catapro/examples/request.json").exists() else {}
result = zymekit.run("catapro", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run catapro --input tools/enzyme_properties/enzyme_kinetics/catapro/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained CataPro inference ('predict') or audit an exported JSON report ('inspect_report'). |
| `sequence` | `string` | No | — | Enzyme amino-acid sequence (whitespace and trailing '*' are removed; sequences >1,000 residues use first 500 + last 500). |
| `substrate_smiles` | `string` | No | — | Substrate SMILES string (passed verbatim to MolT5 and RDKit MACCS keys). |
| `task` | `kcat` \| `km` \| `kcat_over_km` \| `kcat/km` | No | `"kcat"` | Kinetic parameter to predict: 'kcat' (s^-1), 'km' (mM), or 'kcat_over_km' / 'kcat/km' (s^-1 mM^-1). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for ProtT5-XL and kinetics ensemble. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON predictions mapping with fold_predictions_log10, ensemble_size, and prediction_log10. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute tolerance in [0, 1] in log10 units. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

- CPU: ~16 GB RAM recommended for ProtT5-XL-UniRef50, MolT5-base, and the 10-fold ensemble.
- GPU: optional NVIDIA GPU (~12 GB VRAM recommended for ProtT5-XL-UniRef50 in FP32).

- Sequences longer than 1,000 residues are truncated to the first 500 + last 500 residues.
- SMILES strings are not canonicalized because textual MolT5 embeddings depend on input token order.
- Predictions are statistical estimates and should be validated experimentally.

- `Set CATAPRO_DATA ...`: export `CATAPRO_DATA` pointing to the local CataPro model directory.
- `GLIBCXX_3.4.31 not found`: `api.py` automatically preloads `$PREFIX/lib/libstdc++.so.6` via `ctypes.CDLL`.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`, or verify `CUDA_VISIBLE_DEVICES`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/zchwang/CataPro
- https://github.com/zchwang/CataPro/tree/cc89b2c81768665cf6fd76dfda607ce88691f601
- https://github.com/zchwang/CataPro/blob/cc89b2c81768665cf6fd76dfda607ce88691f601/LICENSE
upstream_images:
  overview: https://github.com/zchwang/CataPro/blob/cc89b2c81768665cf6fd76dfda607ce88691f601/models/catapro.png
documentation_images:
- source: https://github.com/zchwang/CataPro/blob/cc89b2c81768665cf6fd76dfda607ce88691f601/models/catapro.png
  file: assets/catapro.png
  sha256: d21f1dd022b722ca1db02a7d8abed756160a95f8c7a6382884012db0847b1d75
```

### License

```yaml
software: MIT
reference: https://github.com/zchwang/CataPro/blob/cc89b2c81768665cf6fd76dfda607ce88691f601/LICENSE
weights: No separate grant was verified for model weights or third-party representations.
data: BRENDA and SABIO-RK data are subject to their respective providers' terms.
redistribution: Retain the MIT copyright and permission notices. Check the separate terms of any referenced data and models.
artwork: Unmodified project documentation from the pinned MIT repository. Keep assets/LICENSE.txt with copies. 
  SHA-256 of each file.
```

### Citation

```bibtex
@misc{catapro,
  title = {{CataPro}},
  author = {{zchwang}},
  howpublished = {\url{https://github.com/zchwang/CataPro/tree/cc89b2c81768665cf6fd76dfda607ce88691f601}},
  note = {Source revision cc89b2c81768665cf6fd76dfda607ce88691f601}
}
```
