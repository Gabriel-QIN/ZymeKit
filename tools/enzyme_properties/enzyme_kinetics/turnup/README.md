# TurNuP

Standalone pretrained inference wrapper and JSON coverage report auditor for **TurNuP** (enzyme turnover number `kcat` prediction from sequence and complete reaction SMILES).

## What It Does

**TurNuP** is a machine-learning predictor for enzyme turnover numbers (`kcat`, s⁻¹) that accounts for the entire enzymatic reaction—both substrates and products—rather than modeling a single substrate in isolation. Developed to generalize better to unseen enzymes and reactions in genome-scale metabolic modeling, it provides accurate `kcat` estimates when complete reaction stoichiometry is known, making it especially useful for biocatalysis pathway design and enzyme variant screening.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained inference combining a fine-tuned ESM-1b CLS/BOS enzyme representation (1,280-dim) with a 2,048-dim RDKit difference reaction fingerprint inside the XGBoost regressor.
- `operation="inspect_report"`: performs a zero-dependency audit of modeled-length coverage in archived TurNuP JSON exports.

**Scientific use cases:**
- Predicting enzyme turnover numbers (`kcat`, s⁻¹) for complete substrate-to-product reactions.
- Screening enzyme variants when reaction stoichiometry is known.
- Auditing exported TurNuP JSON reports for sequence truncation coverage.

## How It Works

Unlike substrate-only predictors, TurNuP explicitly encodes the chemical transformation between reactants and products using RDKit `CreateDifferenceFingerprintForReaction`, which captures bond changes and functional group rearrangements across the balanced reaction. On the protein side, it extracts the layer-33 CLS/BOS representation from a fine-tuned ESM-1b model (`esm1b_t33_650M_UR50S`) to summarize evolutionary and catalytic context. Concatenating the reaction difference fingerprint with the enzyme embedding yields a compact feature vector scored by a gradient-boosted decision tree (XGBoost) regressor in $\log_{10} k_{\text{cat}}$ space.

The reaction difference fingerprint $\mathbf{r}_{\text{diff}}$ is formed from product and substrate fingerprints, concatenated with the fine-tuned ESM-1b CLS embedding $\mathbf{e}_{\text{CLS}}$, and mapped to $\log_{10} k_{\text{cat}}$:

$$
\mathbf{x} = [\mathbf{e}_{\text{CLS}};\, \mathbf{r}_{\text{diff}}], \qquad
\hat{y} = f(\mathbf{x}), \qquad
\hat{k}_{\text{cat}} = 10^{\hat{y}}
$$

**Original repository:** [https://github.com/AlexanderKroll/kcat_prediction_function](https://github.com/AlexanderKroll/kcat_prediction_function)

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, RDKit, and XGBoost (e.g., `prediction-restored/bin/python3.11`) and `TURNUP_DATA` to the local TurnUp model directory:

```bash
export PYTHON_BIN=/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11
export TURNUP_DATA=/data2026/public/ZymeScientist/models/active/TurnUp
bash install.sh --check
```

Point `TURNUP_DATA` to a directory containing:

- `turnup_predict.py` (official wrapper using vendored `turnup_esm`)
- `resources/plm/esm1b_t33_650M_UR50S.pt`
- `resources/data/saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl`
- `resources/data/saved_models/xgboost/xgboost_train_and_test.pkl`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `TURNUP_DATA` can reference the full multi-directory bundle directly.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/TurnUp`

## Quickstart

Run `turnup` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/enzyme_kinetics/turnup/examples/request.json").read_text()) if Path("tools/enzyme_properties/enzyme_kinetics/turnup/examples/request.json").exists() else {}
result = zymekit.run("turnup", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run turnup --input tools/enzyme_properties/enzyme_kinetics/turnup/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/AlexanderKroll/kcat_prediction_function
- https://github.com/AlexanderKroll/kcat_prediction_function/tree/164a646385e333a984886ac9eef44320c8ddfdef
- https://github.com/AlexanderKroll/kcat_prediction_function/blob/164a646385e333a984886ac9eef44320c8ddfdef/LICENSE
- https://doi.org/10.5281/zenodo.8038678
```

### License

```yaml
software: MIT
reference: https://github.com/AlexanderKroll/kcat_prediction_function/blob/164a646385e333a984886ac9eef44320c8ddfdef/LICENSE
weights: The software license alone does not establish the release terms of model files.
data: The README cites a separate Zenodo record. Its data distribution terms were not verified in the software review.
redistribution: Preserve the MIT copyright and permission notices when distributing the source. Check the terms of separately supplied files.
data_reference: https://doi.org/10.5281/zenodo.8038678
```

### Citation

```bibtex
@misc{turnup,
  title = {{TurNup}},
  author = {{AlexanderKroll}},
  howpublished = {\url{https://github.com/AlexanderKroll/kcat_prediction_function/tree/164a646385e333a984886ac9eef44320c8ddfdef}},
  note = {Source revision 164a646385e333a984886ac9eef44320c8ddfdef}
}
```
