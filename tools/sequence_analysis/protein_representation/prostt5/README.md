# ProstT5

![ProstT5 Banner](assets/banner.jpg)

**ProstT5** is a bilingual protein language model built on ProtT5-XL-UniRef50 that translates directly between 1D amino acid sequences and Foldseek 3Di structural alphabet tokens while producing structure-aware 1,024-dimensional embeddings.

Fine-tuned on 17 million high-quality AlphaFoldDB structures represented as 3Di strings, ProstT5 uses directional prefix tokens (`<AA2fold>` and `<fold2AA>`) in a 24-layer encoder–decoder T5 architecture. Its encoder extracts 1,024-dimensional residue hidden states $h_i \in \mathbb{R}^{1024}$ for sequence or 3Di embeddings, while its decoder predicts 3Di structural tokens from sequence or inverse-folds 3Di strings back to amino acids:

$$\bar{h}(x) = \frac{1}{L}\sum_{i=1}^{L} h_i, \qquad P(y_t \mid y_{<t}, x, \text{prefix}) = \mathrm{softmax}(W_o s_t).$$

In enzyme discovery and protein engineering, ProstT5 enables rapid Foldseek-compatible structural alphabet prediction directly from sequence without running full 3D structure folding, inverse sequence sampling from 3Di structural motifs, and structure-informed embedding retrieval across large enzyme libraries.

**In ZymeKit:** This wrapper loads a local offline ProstT5 checkpoint via `PROSTT5_DATA` (`local_files_only=True`) on CPU or CUDA to perform AA-to-3Di translation (`aa_to_3di`, default) and 3Di-to-AA translation (`3di_to_aa`) with per-residue token confidence, as well as 1,024-dimensional mean-pooled/per-residue embeddings and pairwise cosine or Euclidean similarity (`embed`).

## Installation & Model Weights

Download [Rostlab/ProstT5](https://huggingface.co/Rostlab/ProstT5) into a local directory containing `config.json`, `pytorch_model.bin`, `spiece.model`, `tokenizer_config.json`, `special_tokens_map.json`, and `added_tokens.json`, then export `PROSTT5_DATA` before running checks:

```bash
export PROSTT5_DATA="/path/to/Rostlab--ProstT5"
PYTHON_BIN=python bash install.sh --check
python example.py
```

For a fresh Conda environment, set `HTTPS_PROXY` if needed and run `bash install.sh` to install [requirements.txt](requirements.txt) into `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-prostt5`. The wrapper loads weights strictly offline (`local_files_only=True`) and never triggers downloads at runtime.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify prostt5
python zymekit.py run prostt5 --example
python zymekit.py run prostt5 --file tools/sequence_analysis/protein_representation/prostt5/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/sequence_analysis/protein_representation/prostt5
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | `—` | Uppercase amino acid sequence (1–510) or lowercase 3Di string (`3di_to_aa` / `input_type='3di'`). |
| `sequence_b` | `string \| null` | No | `null` | Optional second sequence for pairwise cosine/Euclidean comparison under `operation='embed'`. |
| `operation` | `string` | No | `'aa_to_3di'` | Task to run: `'aa_to_3di'`, `'3di_to_aa'`, or `'embed'`. |
| `input_type` | `string` | No | `'aa'` | Modality (`'aa'` or `'3di'`) when `operation='embed'`. |
| `rare_residues` | `string` | No | `'map_to_x'` | Map rare amino acids (`U`, `Z`, `O`, `B`) to `X` (`'map_to_x'`) or reject (`'reject'`). |
| `num_beams` | `integer` | No | `1` | Beam search width (1–5) for translation decoding. |
| `return_per_residue` | `boolean` | No | `false` | Return `[L x 1024]` per-residue hidden states when `operation='embed'`. |
| `device` | `string` | No | `'cpu'` | Execution device (`'cpu'`, `'cuda'`, or `'auto'`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Executed operation (`'aa_to_3di'`, `'3di_to_aa'`, or `'embed'`). |
| `model` | `string` | Model identifier (`'ProstT5'`). |
| `inference_executed` | `boolean` | Always `true` when model inference completes. |
| `device` | `string` | Resolved execution device (`'cpu'` or `'cuda'`). |
| `predicted_3di` | `string` | Predicted lowercase Foldseek 3Di structural token string (`aa_to_3di`). |
| `predicted_sequence` | `string` | Predicted uppercase amino acid sequence (`3di_to_aa`). |
| `mean_confidence` | `number` | Mean per-token softmax probability across predicted tokens (`aa_to_3di`, `3di_to_aa`). |
| `per_residue_confidence` | `array<number>` | Per-token softmax confidence scores in `[0, 1]`. |
| `embedding` | `array<number>` | 1,024-dimensional mean-pooled ProstT5 encoder vector (`embed`). |
| `cosine_similarity` | `number \| null` | Pairwise cosine similarity when `sequence_b` is provided (`embed`). |

## Limitations & Troubleshooting

- **Memory & Runtime:** Full-precision ProstT5 uses ~11.3 GB of weights (~5.6 GB if using fp16 on GPU). CPU execution is supported without a GPU, while CUDA GPU markedly accelerates autoregressive 3Di translation.
- **Sequence Length:** Inputs are capped at 510 residues/tokens so `<AA2fold>` / `<fold2AA>` plus `</s>` fit within T5's 512-token position budget.

## Sources & Citation

**Source**:
- https://github.com/mheinzinger/ProstT5
- https://huggingface.co/Rostlab/ProstT5
- https://doi.org/10.1093/nargab/lqae150

**License**: MIT

**Citation**:
```bibtex
@article{heinzinger2024prostt5,
  title = {Bilingual language model for protein sequence and structure},
  author = {Heinzinger, Michael and Weissenow, Konstantin and Gomez Sanchez, Joaquin and Henkel, Adrian and Mirdita, Milot and Steinegger, Martin and Rost, Burkhard},
  journal = {NAR Genomics and Bioinformatics},
  year = {2024},
  volume = {6},
  number = {4},
  pages = {lqae150},
  doi = {10.1093/nargab/lqae150}
}
```
