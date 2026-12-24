# GraphEC

Predict EC numbers and catalytic active-site residue scores from a protein chain PDB structure using the pretrained GraphEC 5-fold GNN ensembles (ProtT5-XL + DSSP + 10 A geometric residue graph), or validate a top-five GraphEC text export. Upstream repository: <https://github.com/biomed-AI/GraphEC>.

## What It Does

GraphEC predicts Enzyme Commission (EC) numbers across 5,106 classes and per-residue catalytic active-site scores from a single-chain PDB structure using the pretrained 5-fold `Active_sites` and 5-fold `EC_number` geometric GNN ensembles powered by `ProtT5-XL-UniRef50` embeddings and DSSP secondary-structure/ASA features. It also preserves `operation="inspect_report"` for validating top-five text exports.

**Scientific use cases:**

- Structure-based EC number prediction and catalytic residue prioritization.
- Validation of exported GraphEC top-five prediction reports.

- **Inputs:** `operation`, `pdb`, `chain_id`, `top_k`, `threshold`, `device`, `report`, `check_order`.

## How It Works

GraphEC (Song et al., *Nature Communications* 2024) combines geometric edge/node features derived from backbone (`N`, `CA`, `C`, `O`) and sidechain centroid coordinates within a 10 A contact graph with ProtT5-XL residue embeddings and DSSP descriptors. Each geometric message-passing layer updates residue node state $\mathbf{h}_i$ from its spatial neighbors $\mathcal{N}(i)$ using node and edge features $\mathbf{e}_{ij}$:

$$\mathbf{h}_i^{(\ell+1)} = \phi\!\left(\mathbf{h}_i^{(\ell)}, \sum_{j \in \mathcal{N}(i)} \psi\!\left(\mathbf{h}_i^{(\ell)}, \mathbf{h}_j^{(\ell)}, \mathbf{e}_{ij}\right)\right)$$

The 5-fold `Active_sites` ensemble outputs per-residue catalytic probabilities and the 5-fold `EC_number` ensemble predicts probabilities across 5,106 EC classes.

Official repository: https://github.com/biomed-AI/GraphEC

GraphEC uses geometric graph neural networks on protein structures paired with pretrained sequence representations to predict EC numbers and active-site probabilities.

## Installation & Model Weights

Use an environment containing PyTorch, `torch_geometric`, `torch_scatter`, `transformers`, `sentencepiece`, and `biopython`, plus `mkdssp`:

```bash
./install.sh --check
```

### Model Weights & Assets

Set `GRAPHEC_DATA` to `/data2026/public/ZymeScientist/models/extended/GraphEC`, containing:
- `Active_sites/model/fold{0..4}.ckpt`
- `EC_number/model/fold{0..4}.ckpt`
- `EC_number/data/EC_idx.pkl`
- `feature_models/prot_t5_xl_uniref50/`
- `mkdssp` in `GRAPHEC_DATA/tools/mkdssp`, sibling `GraphEC-pH/tools/mkdssp`, or `PATH`.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("graphec", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run graphec --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/graphec
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/biomed-AI/GraphEC
```

### License

```yaml
data: Use authorized files only
reference: https://github.com/biomed-AI/GraphEC
scope: Independent file reader
upstream_software: Apache-2.0
weights: Not used or distributed
```

### Citation

```bibtex
@misc{graphec,
  title = {GraphEC},
  howpublished = {\url{https://github.com/biomed-AI/GraphEC}}
}
```
