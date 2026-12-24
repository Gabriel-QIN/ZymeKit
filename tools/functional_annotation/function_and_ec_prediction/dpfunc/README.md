# DPFunc

Predict Gene Ontology (GO) terms (CC, BP, MF) from a protein chain PDB structure and optional InterPro domain accessions using the pretrained DPFunc 3-fold ensemble (ESM-2 t33 + GCN + domain-guided attention), run the fixed 1UBI-A reference benchmark, or validate a DPFunc manifest. Upstream repository: <https://github.com/CSUBioGroup/DPFunc>.

## What It Does

DPFunc predicts Gene Ontology (GO) terms across Cellular Component (`cc`, 2,492 terms), Biological Process (`bp`, 19,674 terms), and Molecular Function (`mf`, 6,086 terms) by combining ESM-2 (`esm2_t33_650M_UR50D`, layer 31) residue embeddings, a 12 A C-alpha residue graph, and InterPro domain-guided attention across a 3-fold PyTorch ensemble. It also preserves `operation="predict_reference"` (bundled `1UBI-A` regression check) and `operation="inspect_manifest"` (manifest validator).

**Scientific use cases:**

- GO term annotation from single-chain PDB structures with optional InterPro domain accessions.
- Benchmarking CC/BP/MF 3-fold ensembles on the pinned `1UBI-A` structure.
- Validating DPFunc manifest TSV/CSV files before batch workflows.

- **Inputs:** `operation`, `pdb`, `chain_id`, `interpro_terms`, `ontology`, `min_score`, `top_k`, `device` (see table below).

## How It Works

DPFunc (Wang et al., *Nature Communications* 2025) integrates structural contact graphs with protein language model representations and functional domain annotations using a domain-guided attention mechanism in pure PyTorch (matching the official DGL reference within `~6e-8`). Given residue embeddings $H = [\mathbf{h}_1, \dots, \mathbf{h}_L]$ and an InterPro domain query vector $\mathbf{q}$, domain-guided attention weights each residue as:

$$\alpha_i = \frac{\exp\!\left(\mathbf{q}^\top W_k \mathbf{h}_i / \sqrt{d}\right)}{\sum_{j=1}^L \exp\!\left(\mathbf{q}^\top W_k \mathbf{h}_j / \sqrt{d}\right)}, \quad \mathbf{c} = \sum_{i=1}^L \alpha_i \mathbf{h}_i$$

The resulting context vector $\mathbf{c}$ is fused across the 3-fold ensemble to produce calibrated GO term probabilities.

Official repository: https://github.com/CSUBioGroup/DPFunc

DPFunc fuses residue-level graph representations from protein 3D structure with InterPro domain features via attention pooling to score Gene Ontology terms.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("dpfunc", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run dpfunc --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/dpfunc
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/CSUBioGroup/DPFunc
- https://doi.org/10.1038/s41467-024-54816-8
- https://www.rcsb.org/structure/1UBI
```

### License

```yaml
data: Use authorized files only
reference: https://github.com/CSUBioGroup/DPFunc
scope: Independent manifest reader and the fixed PyTorch regressions for the CC, BP and MF ensembles
upstream_software: MIT
weights: User-supplied local checkpoints. No weights are distributed.
```

### Citation

```bibtex
@misc{dpfunc,
  title = {DPFunc},
  howpublished = {\url{https://github.com/CSUBioGroup/DPFunc}}
}
```
