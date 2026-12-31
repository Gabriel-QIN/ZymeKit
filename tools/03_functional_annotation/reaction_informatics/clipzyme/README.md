# ClipZyme

![ClipZyme Banner](assets/banner.jpg)

**ClipZyme** is a contrastive deep-learning model for reaction-conditioned virtual screening of enzymes, matching target biochemical transformations against candidate enzyme sequences.

ClipZyme aligns protein structure-aware representations and atom-mapped chemical reaction graphs (reactants and products) in a shared 1,280-dimensional L2-normalized embedding space, scoring a query reaction $r$ against each candidate enzyme $e$ by cosine similarity:

$$s(r, e) = \frac{\mathbf{u}_r^\top \mathbf{v}_e}{\lVert \mathbf{u}_r \rVert_2 \lVert \mathbf{v}_e \rVert_2} = \hat{\mathbf{u}}_r^\top \hat{\mathbf{v}}_e$$

In enzyme discovery and engineering, ClipZyme accelerates virtual screening of enzyme libraries to retrieve candidate UniProt catalysts for target reactions and provides dense reaction embeddings for downstream predictive modeling.

**In ZymeKit:** This wrapper encodes a single atom-mapped reaction SMILES (`reactants>>products`) with the pretrained CLIPZyme checkpoint on CPU or CUDA to rank candidate enzymes from the local screening index (`operation="predict"`, default) or return only the 1,280-dimensional reaction embedding (`operation="encode_reaction"`).

## Installation & Model Weights

Use the `zymeforge` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `CLIPZYME_DATA` to the directory containing `files/clipzyme_model.ckpt` and `files/clipzyme_screening_set.p` (or both files directly at root).

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

Minimal CLIPZyme inference modules are bundled in `clipzyme_runtime/`. Requires PyTorch, PyTorch Geometric, and RDKit. Pretrained weights (`clipzyme_model.ckpt`) and screening embeddings (`clipzyme_screening_set.p`) are loaded from `CLIPZYME_DATA`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run clipzyme --example
python zymekit.py run clipzyme --file tools/functional_annotation/reaction_informatics/clipzyme/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/clipzyme
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/pgmikhael/CLIPZyme
- https://arxiv.org/abs/2402.06748

**License**: Apache-2.0

**Citation**:
```bibtex
@article{clipzyme_paper,
  title = {{CLIPZyme}: Reaction-Conditioned Virtual Screening of Enzymes},
  author = {Mikhael, Peter G. and Chinn, Itamar and Barzilay, Regina},
  journal = {arXiv preprint arXiv:2402.06748},
  year = {2024},
  url = {https://arxiv.org/abs/2402.06748}
}
```
