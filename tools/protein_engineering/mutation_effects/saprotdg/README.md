# SaProtDG

![SaProtDG Banner](assets/banner.jpg)

**SaProtDG** is a structure-aware protein language model fine-tuned to predict absolute protein folding stability ($\Delta G$) and single-site mutational stability changes ($\Delta\Delta G$).

SaProtDG fine-tunes the SaProt structure-aware Transformer—whose vocabulary pairs each amino acid with a Foldseek 3Di structural token, or masked `#` tokens in sequence-only mode—using LoRA adapters and a regression head trained on mega-scale experimental folding stability measurements. For a single-site substitution, it estimates the folding free-energy shift directly from predicted mutant and wild-type stabilities:

$$\Delta\Delta G = \Delta G_{\mathrm{mutant}} - \Delta G_{\mathrm{wild\text{-}type}}.$$

In enzyme discovery and engineering, SaProtDG helps prioritize stabilizing point mutations for thermostability campaigns, filter out destabilizing substitutions early in directed evolution pipelines, and estimate stability effects rapidly without expensive physics-based structural minimization.

**In ZymeKit:** The standalone wrapper runs SaProt-ddG in sequence-only masked structure mode (`#` tokens) given a wild-type `sequence` (up to 1,022 residues), a single-site `mutation`, an optional `ensemble` flag to average all three augmented LoRA checkpoints, and a compute `device`. It returns predicted `dg_wild_type`, `dg_mutant`, and `ddg` values along with individual checkpoint ensemble scores.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `transformers`).
- **Environment variable**: Set `SAPROTDG_DATA` to point to the local model checkpoint directory.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run saprotdg --example
python zymekit.py run saprotdg --file tools/protein_engineering/mutation_effects/saprotdg/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/mutation_effects/saprotdg
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/yehlincho/absolute-stability-predictor
- https://doi.org/10.64898/2026.05.19.726285

**Citation**:
```bibtex
@article{cho2026accurate,
  title = {Accurate protein stability prediction for small domains using mega-scale experiments},
  author = {Cho, Yehlin and Tsuboyama, Kotaro and Litberg, Theodore J. and Jung, Michelle D. and Obisesan, Adunoluwa and Wang, Qian and Phoumyvong, Claire M. and Thibeault, Jane and Ovchinnikov, Sergey and Rocklin, Gabriel Jacob},
  journal = {bioRxiv},
  year = {2026},
  doi = {10.64898/2026.05.19.726285}
}
```
