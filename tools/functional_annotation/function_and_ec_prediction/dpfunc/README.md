# DPFunc

![DPFunc Banner](assets/banner.jpg)

**DPFunc** is a structure- and domain-guided deep-learning framework for predicting Gene Ontology (GO) terms across Cellular Component (CC), Biological Process (BP), and Molecular Function (MF).

DPFunc combines ESM-2 (`esm2_t33_650M_UR50D`, layer 31) residue embeddings with a 12 Å C-alpha residue contact graph processed by graph convolution layers and integrates optional InterPro domain features through domain-guided attention over residue representations $H = [\mathbf{h}_1, \dots, \mathbf{h}_L]$:

$$\alpha_i = \frac{\exp\!\left(\mathbf{q}^\top W_k \mathbf{h}_i / \sqrt{d}\right)}{\sum_{j=1}^L \exp\!\left(\mathbf{q}^\top W_k \mathbf{h}_j / \sqrt{d}\right)}, \quad \mathbf{c} = \sum_{i=1}^L \alpha_i \mathbf{h}_i$$

A 3-fold PyTorch ensemble scores 2,492 CC, 19,674 BP, and 6,086 MF terms.

In enzyme discovery and engineering, DPFunc provides comprehensive structure-aware GO annotation, fusing structural contact context with InterPro domain cues to infer molecular functions and biological processes for uncharacterized proteins.

**In ZymeKit:** This wrapper runs the pretrained 3-fold DPFunc ensemble in pure PyTorch on a single-chain PDB structure (up to 1,022 residues) with optional InterPro domain accessions (`operation="predict"`, default) on CPU or CUDA, and also supports `operation="predict_reference"` on `1UBI-A` and `operation="inspect_manifest"` for validating TSV/CSV manifests.

## Installation & Model Weights

Use an environment with PyTorch, `fair-esm`, `joblib`, `scikit-learn`, and `biopython`:

```bash
./install.sh --check
```

### Model Weights & Assets

Set `DPFUNC_DATA` to the assembled DPFunc model directory containing:
- `data/inter_idx.pkl`
- `plm/esm2_t33_650M_UR50D.pt` and `plm/esm2_t33_650M_UR50D-contact-regression.pt`
- `mlb/{cc,bp,mf}_go.mlb`
- `extracted/save_models/DPFunc_model_{cc,bp,mf}_{0,1,2}of3model.pt`

All files are verified by SHA-256 checksum before loading.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run dpfunc --example
python zymekit.py run dpfunc --file tools/functional_annotation/function_and_ec_prediction/dpfunc/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/dpfunc
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run DPFunc inference on provided PDB ('predict'), evaluate the bundled 1UBI-A reference ('predict_reference'), or validate a manifest ('inspect_manifest'). |
| `pdb` | `string | null` | No | `None` | PDB coordinate text containing a single chain with C-alpha atoms (up to 1,022 residues). |
| `chain_id` | `string` | No | `'A'` | Chain identifier to read from pdb. |
| `interpro_terms` | `string | array | null` | No | `None` | Optional InterPro accessions (semicolon/comma/whitespace-separated string or list of strings). |
| `ontology` | `string` | No | `'cc'` | Target GO namespace. |
| `min_score` | `number` | No | `0.0` | Minimum mean sigmoid score threshold to return. |
| `top_k` | `integer | null` | No | `None` | Optional maximum number of top-scoring GO terms to return after thresholding. |
| `device` | `string` | No | `'cpu'` | Compute device for PyTorch inference. Explicit 'cuda' fails if unavailable. |
| `manifest` | `string | null` | No | `None` | For operation='inspect_manifest': a DPFunc manifest with protein_id, split, pdb_file and interpro_terms. |
| `delimiter` | `string` | No | `'tab'` | For operation='inspect_manifest': select tab for TSV or comma for CSV. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** Runs on CPU or NVIDIA CUDA GPU. ESM-2 650M benefits substantially from GPU acceleration.

- Single-chain PDB input only; maximum sequence length is 1,022 residues (ESM-2 limit).
- Does not invoke InterProScan or ESMFold automatically; pass PDB coordinates and optional InterPro accessions directly.
- Scores are raw mean sigmoid outputs across the 3-fold ensemble, not calibrated probabilities.

**Troubleshooting:**

- If `DPFUNC_DATA is not configured for model inference` is raised, export `DPFUNC_DATA`.
- If `Requested CUDA device 0 is unavailable`, use `device="cpu"` or `device="auto"`.

## Sources & Citation

**Source**:
- https://github.com/CSUBioGroup/DPFunc
- https://doi.org/10.1038/s41467-024-54816-8

**License**: MIT

**Citation**:
```bibtex
@article{wang2025dpfunc,
  author = {Wang, Wenkang and Shuai, Yunyan and Zeng, Min and Fan, Wei and Li, Min},
  title = {{DPFunc}: accurately predicting protein function via deep learning with domain-guided structure information},
  journal = {Nature Communications},
  year = {2025},
  volume = {16},
  number = {1},
  pages = {70},
  doi = {10.1038/s41467-024-54816-8}
}
```
