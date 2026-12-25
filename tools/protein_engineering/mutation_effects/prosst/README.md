# ProSST

![ProSST Banner](assets/banner.jpg)

**ProSST** (Protein Sequence and Structure Transformer) is a structure-conditioned protein language model that predicts the functional effects of amino-acid mutations in a zero-shot manner by jointly encoding residue sequence and quantized local 3D structural tokens.

ProSST quantizes each residue's local geometric neighborhood from a 3D PDB structure into 20 discrete structural vocabulary tokens using a graph vector perceptron (GVP) autoencoder (`AE.pt` and `20.joblib`), then processes paired residue and structure tokens through a 12-layer Transformer with disentangled sequence-to-structure and structure-to-sequence attention. For a substitution $x_i \to y_i$ at position $i$, zero-shot fitness is scored via the structure-conditioned log-likelihood ratio:

$$\mathrm{LLR}(x_i \to y_i) = \log P_\theta(y_i \mid x, s) - \log P_\theta(x_i \mid x, s)$$

In enzyme discovery and protein engineering, ProSST prioritizes beneficial substitutions and filters out structurally incompatible mutations directly from experimental crystal structures or predicted models, capturing 3D pocket packing and secondary-structure constraints missed by sequence-only language models.

**In ZymeKit:** The standalone wrapper runs offline 3D structure quantization and `AI4Protein/ProSST-20` zero-shot mutation scoring (`local_files_only=True` from `PROSST_DATA`) on an input `pdb_path` or inline `pdb_text` with optional `chain` selection and single-site `mutations`, returning ranked per-mutation log-likelihood ratios (`score`, `rank`) and quantized `structure_token` assignments.

## Installation & Model Weights

- **Check environment & weights**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `transformers`, `torch-geometric`, `torch-scatter`, `prosst`, `biotite`, `scikit-learn`, `joblib`).
- **Environment variables**:
  - `PROSST_DATA`: Path to the local `AI4Protein--ProSST-20` Hugging Face checkpoint directory (`config.json`, `model.safetensors`, `configuration_prosst.py`, `modeling_prosst.py`).
  - `PROSST_QUANTIZER_DIR`: Optional path to the directory containing the ProSST-20 structure quantizer weights (`AE.pt` and `20.joblib`) if not bundled inside `PROSST_DATA` or the `prosst` package.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify prosst
python zymekit.py run prosst --example
python zymekit.py run prosst --file tools/protein_engineering/mutation_effects/prosst/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/mutation_effects/prosst
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `mutations` | `array` | Yes | — | Non-empty list of 1-indexed single-site substitutions (e.g., `["L8A", "I44A", "K48R"]`, max 200). |
| `pdb_path` | `string \| null` | Conditional | `null` | Path to an input PDB structure file (mutually exclusive with `pdb_text`). |
| `pdb_text` | `string \| null` | Conditional | `null` | Inline PDB coordinate text (mutually exclusive with `pdb_path`). |
| `chain` | `string \| null` | No | `null` | Optional chain ID to extract prior to structure quantization and 1-indexed residue numbering. |
| `device` | `string` | No | `cpu` | Compute device (`cpu`, `auto`, or `cuda`). Explicit `cuda` fails if unavailable. |
| `max_batch_nodes` | `integer` | No | `3000` | Maximum subgraph nodes batched together during structure quantization (`100`–`20000`). |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model identifier (`AI4Protein/ProSST-20`). |
| `inference_executed` | `boolean` | Confirms real local inference completed (`true`). |
| `device` | `string` | Resolved compute device (`cpu` or `cuda`). |
| `chain` | `string` | Extracted PDB chain identifier(s). |
| `sequence_length` | `integer` | Number of quantized residues in the structure. |
| `sequence` | `string` | Extracted wild-type amino-acid sequence matching 1-indexed positions. |
| `structure_vocab_size` | `integer` | Quantizer vocabulary size (`20`). |
| `predictions` | `array` | Ranked mutation predictions (`mutation`, `position`, `wild_type`, `mutant`, `structure_token`, `score`, `rank`). |
| `score_semantics` | `string` | Explanation of the log-likelihood ratio sign and ranking direction. |

## Limitations & Troubleshooting

- Requires standard `ATOM` backbone coordinates (`N`, `CA`, `C`, `O`) for every residue in the selected chain and supports sequences up to 2,046 residues.
- Single-site substitutions only; multi-mutant epistasis is not jointly evaluated in this wrapper.
- Ensure `PROSST_DATA` points to a complete local `AI4Protein--ProSST-20` checkpoint directory and `PROSST_QUANTIZER_DIR` points to `AE.pt` + `20.joblib`.

## Sources & Citation

**Source**:
- https://github.com/ai4protein/ProSST
- https://huggingface.co/AI4Protein/ProSST-20

**License**: CC-BY-NC-ND-4.0

**Citation**:
```bibtex
@inproceedings{li2024prosst,
  title = {{ProSST}: Protein Language Modeling with Quantized Structure and Disentangled Attention},
  author = {Mingchen Li and Yang Tan and Xinzhu Ma and Bozitao Zhong and Huiqun Yu and Ziyi Zhou and Wanli Ouyang and Bingxin Zhou and Pan Tan and Liang Hong},
  booktitle = {The Thirty-eighth Annual Conference on Neural Information Processing Systems},
  year = {2024}
}
```
