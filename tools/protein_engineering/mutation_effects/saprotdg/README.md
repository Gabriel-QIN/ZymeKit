# SaProt-ddG

[Mutation Effects](../README.md) · `saprotdg` · [Implementation audit](../../../../TOOL_AUDIT.md)

Standalone Python API (`api.py`).

Structure-aware protein language model wrapper predicting single-site mutation thermodynamic stability changes ($\Delta\Delta G$).

## What It Does
- **Inputs**: A wild-type `sequence` (or structure-aware token sequence) and single-site `mutations`.
- **Outputs**: Predicted $\Delta\Delta G = \Delta G_{\mathrm{mut}} - \Delta G_{\mathrm{wt}}$ values per mutation.
- **Use cases**: (1) Prioritizing stabilizing single mutations; (2) Filtering destabilizing substitutions in enzyme engineering; (3) Comparing sequence-only vs. structure-informed stability predictions.

## How It Works
SaProt-ddG fine-tunes a structure-aware protein language model (using amino-acid and Foldseek 3Di tokens, or masked 3Di tokens in sequence-only mode) to regress single-point thermodynamic stability shifts:

$$\Delta\Delta G = \Delta G_{\mathrm{mutant}} - \Delta G_{\mathrm{wild\text{-}type}}.$$

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `transformers`).
- **Environment variable**: Set `SAPROTDG_DATA` to point to the local model checkpoint directory.

## Quickstart
### Python (`zyme_tools`)
```python
import zyme_tools

result = zyme_tools.run("saprotdg", **request)
```

### CLI (`zyme_tools.py`)
```bash
python3 zyme_tools.py run saprotdg @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/mutation_effects/saprotdg/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Wild-type protein sequence using the 20 standard amino acids (max 1,022 residues after whitespace removal). |
| `mutation` | `string` | Yes | — | Single-site substitution in standard format (e.g., 'L8A'). |
| `ensemble` | `boolean` | No | `false` | Average all 3 augmented LoRA checkpoints when true; otherwise use the first checkpoint. |
| `device` | `string` | No | `cpu` | Compute device for SaProt-ddG inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `mode` | `string` |  |
| `sequence_length` | `integer` |  |
| `mutation` | `string` |  |
| `ddg_definition` | `string` |  |
| `units` | `string` |  |
| `dg_wild_type` | `number` |  |
| `dg_mutant` | `number` |  |
| `ddg` | `number` |  |
| `ensemble_size` | `integer` |  |
| `wild_type_members` | `array` |  |
| `mutant_members` | `array` |  |

## Limitations & Troubleshooting
- Single-site mutations only in this wrapper.
- Sequence-only masked mode is less accurate than full 3Di structure-conditioned scoring.
- Requires local checkpoint assets under `SAPROTDG_DATA`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/yehlincho/absolute-stability-predictor
catalog_id: saprotdg
web_id: saprotdg
source_record: legacy
attribution: The legacy reference points to an absolute-stability project. The exact correspondence to
  the SaProt-ddG label remains open.
```

### License

```yaml
data: unverified
redistribution: The association with a repository does not establish license coverage for all model files.
  Software, weights and third-party terms remain unverified for this record.
reference: https://github.com/yehlincho/absolute-stability-predictor
software: unverified
weights: unverified
documentation_images: No third-party artwork included. Image rights have not been verified.
packaging: Catalog documentation only. No source distribution, program, data or model weights are bundled.
```

### Citation

```bibtex
@misc{saprotdg,
  title = {SaProt-ddG},
  howpublished = {\url{https://github.com/yehlincho/absolute-stability-predictor}}
}
```
