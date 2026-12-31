# multiEVOLVE

![multiEVOLVE Banner](assets/banner.jpg)

**MULTI-evolve** models combinatorial multi-mutant fitness landscapes and epistasis to nominate high-order protein variants from compact single- and double-mutant datasets or zero-shot protein language model scores.

This standalone toolkit supports two offline modes:
1. **`train_and_score`** (supervised): Encodes experimental variants via one-hot site matrices (`onehot`) or local ESM-2 650M delta embeddings (`esm2`), trains an ensemble of PyTorch fully connected neural networks alongside a **Ridge additive linear baseline**, and reports `predicted_score`, epistemic uncertainty (`predicted_std`), `additive_baseline_score`, and `epistasis_delta`.
2. **`zero_shot_epistasis`**: Uses local **ESM-2 650M** (`esm2_t33_650M_UR50D.pt`) to compare the additive sum of single-mutant wild-type marginal LLRs against mutant-context LLRs, quantifying pairwise/higher-order epistatic interaction.

## Installation & Model Weights
- **Conda environment**: `multievolve` (`$MULTIEVOLVE_ENV`), providing `torch 2.6.0+cu124`, `fair-esm 2.0.0`, `scikit-learn 1.6.1`, `scipy 1.15.2`, and `numpy 1.26.4`.
- **Optional ESM-2 weights** (for `encoding="esm2"` or `mode="zero_shot_epistasis"`): `esm2_t33_650M_UR50D.pt` (set `MULTIEVOLVE_ESM_PATH` or pass `esm2_path`).

## Quickstart

```bash
cd tools/protein_engineering/mutation_effects/multievolve
CUDA_VISIBLE_DEVICES=0 "$MULTIEVOLVE_ENV/bin/python" api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["predictions"])
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `wt_sequence` | `string` | Yes | — | Wild-type amino-acid sequence. |
| `candidate_variants` | `array` | Yes | — | Multi-mutant variants (lists or slash-separated strings). |
| `training_variants` | `array` | No | `null` | Experimental `{"mutations": [...], "score": float}` entries for supervised training. |
| `mode` | `string` | No | `auto` | `"auto"`, `"train_and_score"`, or `"zero_shot_epistasis"`. |
| `encoding` | `string` | No | `onehot` | `"onehot"` or `"esm2"` feature encoding for supervised mode. |
| `ensemble_size` | `integer` | No | `5` | Number of FCN models in the ensemble. |
| `device` | `string` | No | `auto` | Execution device (`cpu`, `cuda`, or `auto`). |
| `esm2_path` | `string` | No | — | Override path to `esm2_t33_650M_UR50D.pt`. |

## Limitations & Troubleshooting
- Supervised epistasis extrapolation depends critically on the diversity and measurement quality of `training_variants`; always inspect `additive_baseline_score` alongside `predicted_score`.
- Strictly offline; missing local ESM-2 weights fail with `FileNotFoundError` rather than downloading remotely.

## Sources & Citation
- **Source**: https://github.com/VincentQTran/MULTI-evolve
- **Paper**: Tran et al., *MULTI-evolve*, *Science* (2026).
