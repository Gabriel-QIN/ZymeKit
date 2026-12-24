# SaProt-ddG

Standalone Python API (`api.py`).

Structure-aware protein language model wrapper predicting single-site mutation thermodynamic stability changes ($\Delta\Delta G$).

## What It Does

SaProt-ddG is a structure-aware protein language model fine-tuned to predict thermodynamic stability changes ($\Delta\Delta G$) caused by single-site amino-acid substitutions. By incorporating local structural alphabet cues alongside sequence context, it captures packing and burial effects more accurately than sequence-only language models while avoiding expensive physics-based minimization.

In ZymeKit, the standalone API accepts a wild-type `sequence` (or structure-aware token sequence) and a list of single-site `mutations`. It returns the predicted $\Delta\Delta G = \Delta G_{\mathrm{mut}} - \Delta G_{\mathrm{wt}}$ value for each mutation.

**Scientific use cases:**
- Prioritizing stabilizing single-point mutations for thermostability campaigns.
- Filtering destabilizing substitutions early in enzyme engineering pipelines.
- Comparing sequence-only predictions against structure-informed stability estimates.

## How It Works

SaProt-ddG fine-tunes the SaProt structure-aware Transformer—whose vocabulary pairs each amino acid with a Foldseek 3Di structural token, or masked 3Di tokens when run in sequence-only mode—using a regression head trained on experimental stability measurements. For each substitution, it directly estimates the folding free-energy shift:

$$\Delta\Delta G = \Delta G_{\mathrm{mutant}} - \Delta G_{\mathrm{wild\text{-}type}}.$$

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `transformers`).
- **Environment variable**: Set `SAPROTDG_DATA` to point to the local model checkpoint directory.

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("saprotdg", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run saprotdg @examples/request.json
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
