# ESMC

![ESMC Banner](assets/banner.jpg)

**ESMC** (ESM Cambrian) is EvolutionaryScale's parallel masked protein language model family trained for scalable representation learning and evolutionary fitness modeling.

The local deployment wraps **ESMC-6B** (80 Transformer layers, 40 attention heads, `d_model = 2560`, 6-shard safetensors) to provide:
- Sequence-level embeddings (`mean`, `cls`, or `both`) and optional per-residue representations.
- Per-residue masked-LM logits and log-probabilities over the 20 standard amino acids.
- Zero-shot wild-type marginal mutation scoring:

$$\mathrm{LLR}(i, a_{\mathrm{wt}} \to a_{\mathrm{mut}}) = \log P(a_{\mathrm{mut}} \mid x) - \log P(a_{\mathrm{wt}} \mid x).$$

## Installation & Model Weights
- **Conda environment**: `esmfold2` (`$ESMFOLD2_ENV`), providing `torch 2.13.0+cu126` and the local `esm.models.esmc` runtime (set `ESMC_RUNTIME_DIR` if not installed).
- **Model weights**: set `ESMC_MODEL_PATH` to the local `esmc-6b` directory (complete 6-shard safetensors, ~24 GB).
- **Environment variables**: Override with `ESMC_MODEL_PATH` (or `ESMC_DATA`) and `ESMC_RUNTIME_DIR`.

## Quickstart

```bash
cd tools/sequence_analysis/protein_representation/esmc
CUDA_VISIBLE_DEVICES=0 "$ESMFOLD2_ENV/bin/python" api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["embedding_dim"], len(result["mean_embedding"]), result["predictions"])
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Input protein amino-acid sequence. |
| `mode` | `string` | No | `embed` | `"embed"`, `"logits"`, or `"score"`. |
| `pooling` | `string` | No | `mean` | `"mean"`, `"cls"`, or `"both"`. |
| `mutations` | `array` | When `mode="score"` | — | List of 1-indexed mutations in `WT<pos>MUT` format. |
| `return_per_residue` | `boolean` | No | `false` | Include `[L, D]` per-residue embeddings. |
| `return_logits` | `boolean` | No | `false` | Include `[L, 20]` logits and log-probabilities. |
| `device` | `string` | No | `auto` | Execution device (`cpu`, `cuda`, or `auto`). |
| `dtype` | `string` | No | auto | `bfloat16` (CUDA default), `float16`, or `float32`. |
| `model_path` | `string` | No | — | Override directory containing local ESMC weights. |

## Limitations & Troubleshooting
- Uses pure PyTorch SDPA attention fallback when `flash-attn` is not installed.
- ESMC-6B requires ~12 GB GPU VRAM in `bfloat16` (or ~24 GB in `float32`).
- Strictly offline (`local_files_only=True`); never triggers network downloads.

## Sources & Citation
- **Source**: https://github.com/evolutionaryscale/esm
- **License**: Cambrian Open License / EvolutionaryScale terms.
