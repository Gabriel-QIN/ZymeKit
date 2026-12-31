# TurNuP

![TurNuP Banner](assets/banner.jpg)

**TurNuP** is a machine-learning predictor of enzyme turnover numbers (`kcat`, s⁻¹) that models the complete enzymatic reaction—both substrates and products—rather than considering a single substrate in isolation. Trained on wild-type natural enzyme–reaction pairs, it is designed to generalize to kinetically uncharacterized enzymes and reactions when complete reaction stoichiometry is available.

TurNuP encodes the chemical transformation between reactants and products with a 2,048-dimensional RDKit difference reaction fingerprint $\mathbf{r}_{\text{diff}}$ (`CreateDifferenceFingerprintForReaction`), capturing bond changes and functional-group rearrangements across the balanced reaction. On the protein side, it extracts a 1,280-dimensional layer-33 CLS/BOS representation $\mathbf{e}_{\text{CLS}}$ from a fine-tuned ESM-1b (`esm1b_t33_650M_UR50S`) model, concatenates both vectors, and scores them with a gradient-boosted decision tree (XGBoost) regressor in $\log_{10} k_{\text{cat}}$ space:

$$
\mathbf{x} = [\mathbf{e}_{\text{CLS}};\, \mathbf{r}_{\text{diff}}], \qquad
\hat{y} = f(\mathbf{x}), \qquad
\hat{k}_{\text{cat}} = 10^{\hat{y}}
$$

In enzyme discovery and engineering, TurNuP is used to estimate turnover numbers for genome-scale metabolic models, evaluate candidate enzymes for multi-step biocatalytic pathways with known reaction stoichiometry, and screen uncharacterized orthologs.

**In ZymeKit:** This wrapper runs pretrained TurNuP inference (`operation="predict"`) from a protein sequence and substrate/product SMILES using fine-tuned ESM-1b embeddings, RDKit difference reaction fingerprints, and XGBoost. It also supports zero-dependency auditing of modeled-length coverage in archived TurNuP JSON exports (`operation="inspect_report"`).

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, RDKit, and XGBoost (e.g., `prediction-restored/bin/python3.11`) and `TURNUP_DATA` to the local TurnUp model directory:

```bash
export PYTHON_BIN=/path/to/conda/envs/tool/bin/python3.11
export TURNUP_DATA=/path/to/model_weights
bash install.sh --check
```

Point `TURNUP_DATA` to a directory containing:

- `turnup_predict.py` (official wrapper using vendored `turnup_esm`)
- `resources/plm/esm1b_t33_650M_UR50S.pt`
- `resources/data/saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl`
- `resources/data/saved_models/xgboost/xgboost_train_and_test.pkl`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `TURNUP_DATA` can reference the full multi-directory bundle directly.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run turnup --example
python zymekit.py run turnup --file tools/enzyme_properties/enzyme_kinetics/turnup/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/enzyme_kinetics/turnup
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained TurNuP inference ('predict') or audit modeled-length coverage ('inspect_report'). |
| `sequence` | `string` | No | — | Enzyme amino-acid sequence (truncated to 1,022 residues by the official ESM-1b pipeline). |
| `substrate_smiles` | `string` | No | — | Semicolon-separated substrate SMILES, InChI, or KEGG IDs. |
| `product_smiles` | `string` | No | — | Semicolon-separated product SMILES, InChI, or KEGG IDs (required for operation='predict'). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for ESM-1b embedding. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON predictions mapping for task kcat with sequence_length and modeled_sequence_length. |
| `require_full_length` | `boolean` | No | `false` | For operation='inspect_report': reject reports containing any truncated record. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

- CPU: ~8 GB RAM recommended for ESM-1b (650M) and the XGBoost model.
- GPU: optional NVIDIA GPU (~4 GB VRAM recommended for ESM-1b).

- Both substrates and products are required; substrate-only inference is not defined.
- Sequences longer than 1,022 residues are truncated to the first 1,022 residues.
- Predictions are statistical estimates and should be validated experimentally.

- `Set TURNUP_DATA ...`: export `TURNUP_DATA` pointing to the local TurnUp model directory.
- `GLIBCXX_3.4.31 not found`: `api.py` automatically preloads `$PREFIX/lib/libstdc++.so.6` via `ctypes.CDLL`.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`, or verify `CUDA_VISIBLE_DEVICES`.

## Sources & Citation

**Source**:
- https://github.com/AlexanderKroll/kcat_prediction_function
- https://doi.org/10.5281/zenodo.8038678

**License**: MIT

**Citation**:
```bibtex
@misc{turnup,
  author = {Kroll, Alexander and others},
  title = {Turnover number predictions for kinetically uncharacterized enzymes using machine and deep learning},
  howpublished = {\url{https://github.com/AlexanderKroll/kcat_prediction_function}},
  note = {Model weights and data: Zenodo DOI 10.5281/zenodo.8038678}
}
```
