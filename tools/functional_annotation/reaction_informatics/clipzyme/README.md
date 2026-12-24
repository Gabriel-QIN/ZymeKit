# CLIPZyme

Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the screening index by cosine similarity. Upstream repository: <https://github.com/pgmikhael/CLIPZyme>.

## What It Does

Encode an atom-mapped biochemical reaction with pretrained CLIPZyme and rank candidate enzymes from the local screening index by cosine similarity, or return the 1280-dimensional L2-normalized reaction embedding.

**Scientific use cases:**

Screen enzyme libraries for candidate catalysts of a target atom-mapped reaction, retrieve ranked UniProt accessions, or extract reaction embeddings for downstream modeling.

- **Inputs:** `reaction`, `operation`, `top_k`, `device`, `include_embedding`.

- **Outputs:** `operation`, `model`, `inference_executed`, `device`, `score_type`, `embedding_dim`, `embedding_norm`, `screening_size` (see table below).

## How It Works

CLIPZyme learns a joint embedding space connecting reaction graphs (reactants and products with atom mappings) and enzyme protein representations via contrastive learning. At inference time, a query reaction $r$ and candidate enzyme $e$ are encoded into 1280-dimensional L2-normalized vectors $\mathbf{u}_r, \mathbf{v}_e \in \mathbb{R}^{1280}$ and scored via cosine similarity:

$$s(r, e) = \frac{\mathbf{u}_r^\top \mathbf{v}_e}{\lVert \mathbf{u}_r \rVert_2 \lVert \mathbf{v}_e \rVert_2} = \hat{\mathbf{u}}_r^\top \hat{\mathbf{v}}_e$$

Official repository: https://github.com/pgmikhael/CLIPZyme

CLIPZyme aligns protein structure embeddings and chemical reaction transition-state embeddings in a shared contrastive space, scoring enzyme–reaction compatibility by cosine similarity.

## Installation & Model Weights

Use the `zymeforge` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `CLIPZYME_DATA` to the directory containing `files/clipzyme_model.ckpt` and `files/clipzyme_screening_set.p` (or both files directly at root).

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

Minimal CLIPZyme inference modules are bundled in `clipzyme_runtime/`. Requires PyTorch, PyTorch Geometric, and RDKit. Pretrained weights (`clipzyme_model.ckpt`) and screening embeddings (`clipzyme_screening_set.p`) are loaded from `CLIPZYME_DATA`.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("clipzyme", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run clipzyme --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/clipzyme
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `reaction` | `string` | Yes | `—` | Atom-mapped reaction SMILES in 'reactants>>products' format with unique nonzero atom map numbers identical on both sides. |
| `operation` | `string` | No | `'predict'` | Screen enzymes against the local CLIPZyme screening set ('predict') or return only the 1280-dim reaction embedding ('encode_reaction'). |
| `top_k` | `integer` | No | `10` | Maximum number of ranked enzyme hits to return when operation='predict'. |
| `device` | `string` | No | `'cpu'` | Compute device for CLIPZyme inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `include_embedding` | `boolean` | No | `False` | When operation='predict', also include the 1280-dim normalized reaction embedding. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `score_type` | `string` |  |
| `embedding_dim` | `integer` |  |
| `embedding_norm` | `number` |  |
| `screening_size` | `integer` |  |
| `predictions` | `array` |  |
| `reaction_embedding` | `array` |  |

## Limitations & Troubleshooting

**Hardware:** Verified on both Linux x86-64 CPU and NVIDIA GPU. Loading the 2.6 GB checkpoint requires ~4-6 GB RAM.

Input reactions must have complete, unique, nonzero atom mappings matching between reactants and products. Scoring uses the precomputed enzyme screening index configured in `CLIPZYME_DATA`.

**Troubleshooting:**

Ensure `CLIPZYME_DATA` contains `clipzyme_model.ckpt` and `clipzyme_screening_set.p` (either under `files/` or at root), and include `zymeforge/lib` in `LD_LIBRARY_PATH` if RDKit reports a missing `GLIBCXX` symbol.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/pgmikhael/CLIPZyme
- https://github.com/pgmikhael/CLIPZyme/tree/6e48ae05e2cf705af16368afc579246d80767326
- https://github.com/pgmikhael/CLIPZyme/blob/6e48ae05e2cf705af16368afc579246d80767326/LICENSE.txt
- https://arxiv.org/abs/2402.06748
```

### License

```yaml
software: Apache-2.0 (CLIPZyme source)
weights: Not required by the molecular graph operation. No separate checkpoint terms were verified.
data: The graph operation reads supplied molecular records. External data collections require an independent license review.
redistribution: Include the Apache license and applicable notices, identify changed files and review the licenses of all distributed dependencies.
reference: https://github.com/pgmikhael/CLIPZyme/blob/6e48ae05e2cf705af16368afc579246d80767326/LICENSE.txt
```

### Citation

```bibtex
@misc{clipzyme,
  title = {{CLIPZyme}},
  howpublished = {\url{https://github.com/pgmikhael/CLIPZyme/tree/6e48ae05e2cf705af16368afc579246d80767326}},
  note = {Source revision 6e48ae05e2cf705af16368afc579246d80767326}
}

@article{clipzyme_paper,
  title = {{CLIPZyme: Reaction-Conditioned Virtual Screening of Enzymes}},
  author = {Mikhael, Peter G. and Chinn, Itamar and Barzilay, Regina},
  journal = {arXiv preprint arXiv:2402.06748},
  year = {2024},
  url = {https://arxiv.org/abs/2402.06748}
}
```
