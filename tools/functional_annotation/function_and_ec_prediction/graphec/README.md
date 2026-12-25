# GraphEC

![GraphEC Banner](assets/banner.jpg)

**GraphEC** is a structure-based deep-learning framework for predicting Enzyme Commission (EC) numbers and per-residue catalytic active-site probabilities from 3D protein structures.

GraphEC builds a 10 Å geometric residue contact graph from backbone (`N`, `CA`, `C`, `O`) and sidechain centroid coordinates, combines these geometric descriptors with `ProtT5-XL-UniRef50` residue embeddings and DSSP secondary-structure/accessibility features, and updates each residue state $\mathbf{h}_i$ via geometric message passing:

$$\mathbf{h}_i^{(\ell+1)} = \phi\!\left(\mathbf{h}_i^{(\ell)}, \sum_{j \in \mathcal{N}(i)} \psi\!\left(\mathbf{h}_i^{(\ell)}, \mathbf{h}_j^{(\ell)}, \mathbf{e}_{ij}\right)\right)$$

Dedicated 5-fold geometric GNN ensembles output per-residue catalytic active-site probabilities and class scores across 5,106 EC numbers.

In enzyme discovery and engineering, GraphEC supports simultaneous functional classification and active-site localization on experimental or predicted 3D structures, helping prioritize catalytic residues even when sequence identity to characterized enzymes is low.

**In ZymeKit:** This wrapper runs the pretrained 5-fold `Active_sites` and 5-fold `EC_number` GraphEC ensembles on a single-chain PDB structure (`operation="predict"`, default) on CPU or CUDA, and also supports `operation="inspect_report"` to validate exported top-five GraphEC text reports.

## Installation & Model Weights

Use an environment containing PyTorch, `torch_geometric`, `torch_scatter`, `transformers`, `sentencepiece`, and `biopython`, plus `mkdssp`:

```bash
./install.sh --check
```

### Model Weights & Assets

Set `GRAPHEC_DATA` to `/path/to/model_weights`, containing:
- `Active_sites/model/fold{0..4}.ckpt`
- `EC_number/model/fold{0..4}.ckpt`
- `EC_number/data/EC_idx.pkl`
- `feature_models/prot_t5_xl_uniref50/`
- `mkdssp` in `GRAPHEC_DATA/tools/mkdssp`, sibling `GraphEC-pH/tools/mkdssp`, or `PATH`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run graphec --example
python zymekit.py run graphec --file tools/functional_annotation/function_and_ec_prediction/graphec/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/graphec
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run GraphEC inference ('predict') or validate an exported top-five text file ('inspect_report'). |
| `pdb` | `string | null` | No | `None` | PDB coordinate text containing a single chain with N, CA, C, and O backbone atoms. |
| `chain_id` | `string` | No | `'A'` | Chain identifier to read from pdb. |
| `top_k` | `integer` | No | `5` | Maximum number of top-scoring EC predictions to return. |
| `threshold` | `number | null` | No | `None` | Optional minimum mean sigmoid score filter applied within top_k. |
| `device` | `string` | No | `'cpu'` | Compute device for PyTorch/ProtT5 inference. Explicit 'cuda' fails if unavailable. |
| `report` | `string | null` | No | `None` | For operation='inspect_report': exported GraphEC top-five text report. |
| `check_order` | `boolean` | No | `True` | For operation='inspect_report': require displayed scores to be non-increasing. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** ProtT5-XL-UniRef50 (~11.3 GB checkpoint) requires ~12+ GB RAM on CPU or ~6+ GB VRAM in fp16 on GPU.

- Single-chain PDB input with `N`, `CA`, `C`, and `O` atoms required.
- Does not apply optional label-diffusion post-processing (returns raw 5-fold mean sigmoid probabilities).

**Troubleshooting:**

- If `GRAPHEC_DATA is not configured` is raised, export `GRAPHEC_DATA`.
- If `mkdssp binary not found`, ensure `mkdssp` is installed on `PATH` or under `$GRAPHEC_DATA/tools/mkdssp`.

## Sources & Citation

**Source**:
- https://github.com/biomed-AI/GraphEC
- https://doi.org/10.1038/s41467-024-52533-w

**Citation**:
```bibtex
@article{song2024graphec,
  author = {Song, Yidong and Yuan, Qianmu and Chen, Sheng and Zeng, Yuansong and Zhao, Huiying and Yang, Yuedong},
  title = {Accurately predicting enzyme functions through geometric graph learning on {ESMFold}-predicted structures},
  journal = {Nature Communications},
  year = {2024},
  doi = {10.1038/s41467-024-52533-w}
}
```
