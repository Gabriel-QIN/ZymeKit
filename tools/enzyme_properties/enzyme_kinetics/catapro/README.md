# CataPro

![CataPro Banner](assets/banner.jpg)

**CataPro** is a deep-learning framework for predicting enzyme kinetic parameters—turnover number (`kcat`, s⁻¹), Michaelis constant (`km`, mM), and catalytic efficiency (`kcat_over_km`, s⁻¹ mM⁻¹)—directly from amino-acid sequences and substrate SMILES without requiring 3D protein structures. Using a 10-fold neural network ensemble, it delivers both point estimates and fold-to-fold dispersion to indicate prediction stability.

CataPro represents each enzyme sequence with mean-pooled ProtT5-XL-UniRef50 residue embeddings and encodes each substrate by concatenating a MolT5-base SMILES embedding with a 167-bit RDKit MACCS structural fingerprint, trained on curated kinetic data from BRENDA and SABIO-RK. For each kinetic endpoint $p \in \{k_{\text{cat}},\, K_m,\, k_{\text{cat}}/K_m\}$, 10 fold-specific neural networks $f_{p,m}$ independently score the fused vector $\mathbf{x}$, and their $\log_{10}$ predictions are averaged and back-transformed to linear scale:

$$
\hat{y}_p = \frac{1}{10} \sum_{m=1}^{10} f_{p,m}(\mathbf{x}), \qquad \hat{v}_p = 10^{\hat{y}_p}
$$

In enzyme discovery and engineering, CataPro is used to screen enzyme–substrate pairs across diverse protein families and small-molecule scaffolds, gauge prediction consistency from 10-fold ensemble dispersion, and prioritize candidates for kinetic characterization and metabolic engineering.

**In ZymeKit:** This wrapper runs pretrained 10-fold CataPro ensemble inference (`operation="predict"`) using ProtT5-XL-UniRef50 embeddings, MolT5-base SMILES embeddings, and RDKit MACCS fingerprints for `kcat`, `km`, or `kcat_over_km`. It also supports zero-dependency auditing of archived CataPro JSON exports for ensemble size and mean consistency (`operation="inspect_report"`).

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, RDKit, and Transformers (e.g., `prediction-restored/bin/python3.11`) and `CATAPRO_DATA` to the local CataPro model directory:

```bash
export PYTHON_BIN=/path/to/conda/envs/tool/bin/python3.11
export CATAPRO_DATA=/path/to/model_weights
bash install.sh --check
```

Point `CATAPRO_DATA` to a directory containing:

- `catapro_predict.py`
- `official/inference/{model.py,act_model.py}`
- `official/models/{kcat_models,Km_models,act_models}/` (10 fold checkpoints each)
- `model/prot_t5_xl_uniref50/` and `model/molt5-base-smiles2caption/`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `CATAPRO_DATA` can reference the full multi-directory bundle directly.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run catapro --example
python zymekit.py run catapro --file tools/enzyme_properties/enzyme_kinetics/catapro/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/enzyme_kinetics/catapro
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/zchwang/CataPro

**License**: MIT

**Citation**:
```bibtex
@misc{catapro,
  title = {{CataPro}},
  author = {{zchwang}},
  howpublished = {\url{https://github.com/zchwang/CataPro}}
}
```
