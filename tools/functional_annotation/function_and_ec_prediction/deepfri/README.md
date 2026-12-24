# DeepFRI

Predict GO terms (CC, BP, MF) or EC numbers from a protein sequence (DeepCNN) or C-alpha structure (GraphConv) using DeepFRI pretrained models, run the fixed public reference benchmark, or inspect an exported CSV report. Upstream repository: <https://github.com/flatironinstitute/DeepFRI>.

## What It Does

DeepFRI predicts Gene Ontology (GO) terms (Cellular Component, Biological Process, Molecular Function) and Enzyme Commission (EC) numbers using pretrained DeepCNN sequence models and GraphConv structure models converted from the official Keras checkpoints to PyTorch. It also preserves `operation="predict_reference"` for fixed public benchmarks (`1S3P-A`, `1UBI-A`) and `operation="inspect_report"` for validating four-column DeepFRI CSV exports.

**Scientific use cases:**

- Functional annotation of uncharacterized enzymes from sequence or C-alpha structure.
- Comparison of sequence-only CNN predictions against structure-aware GraphConv predictions.
- Reproducible regression testing on the bundled `1S3P-A` and `1UBI-A` fixtures.
- Format validation of exported DeepFRI CSV annotation tables.

- **Inputs:** `operation`, `sequence`, `pdb`, `chain_id`, `variant`, `ontology`, `min_score`, `top_k` (see table below).

## How It Works

DeepFRI (Gligorijevic et al., *Nature Communications* 2021) combines sequence and protein contact-graph deep learning architectures to assign functional annotations across four label sets: CC (555 terms), BP (3,442 terms), MF (942 terms), and EC (1,376 classes). For a residue contact graph with adjacency matrix $A$ and node features $H^{(0)}$, each graph convolution layer updates residue representations as:

$$H^{(\ell+1)} = \sigma\!\left(\tilde{D}^{-1/2} \tilde{A} \tilde{D}^{-1/2} H^{(\ell)} W^{(\ell)}\right)$$

where $\tilde{A} = A + I$ and $\tilde{D}_{ii} = \sum_j \tilde{A}_{ij}$. Pooled representations are mapped to per-term probabilities via element-wise sigmoid $\hat{y}_k = \sigma(z_k)$.

Official repository: https://github.com/flatironinstitute/DeepFRI

DeepFRI combines a pretrained LSTM language model with a Graph Convolutional Network (GCN) over the protein residue contact map to predict GO terms and EC numbers.

## Installation & Model Weights

Use an environment containing PyTorch, h5py, and Biopython (for PDB parsing):

```bash
./install.sh --check
```

### Model Weights & Assets

Set `DEEPFRI_DATA` to the directory containing the official DeepFRI trained model pairs (`*.hdf5` and `*_model_params.json`), or pre-converted PyTorch `.pt` files (`deepfri_{cc,bp,mf,ec}.pt`, `deepfri_graph_{cc,bp,mf,ec}.pt`). All checkpoints and label tables are SHA-256 verified before inference.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("deepfri", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run deepfri --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/deepfri
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run DeepFRI inference on provided sequence/PDB ('predict'), evaluate the bundled public reference ('predict_reference'), or validate a CSV report ('inspect_report'). |
| `sequence` | `string | null` | No | `None` | Amino-acid sequence for operation='predict' with variant='sequence'. |
| `pdb` | `string | null` | No | `None` | PDB coordinate text for operation='predict' with variant='structure'. |
| `chain_id` | `string` | No | `'A'` | Chain identifier to read from pdb when variant='structure'. |
| `variant` | `string` | No | `'sequence'` | Select the DeepCNN sequence model or GraphConv structure model. |
| `ontology` | `string` | No | `'cc'` | Target ontology or Enzyme Commission label set. |
| `min_score` | `number` | No | `0.1` | Minimum per-term probability threshold to return. |
| `top_k` | `integer | null` | No | `None` | Optional limit on returned top-scoring terms after thresholding. |
| `device` | `string` | No | `'cpu'` | Compute device for PyTorch inference. Explicit 'cuda' fails if unavailable. |
| `report` | `string | null` | No | `None` | For operation='inspect_report': a four-column DeepFRI CSV with an optional banner. |
| `require_names` | `boolean` | No | `False` | For operation='inspect_report': reject blank term descriptions if enabled. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** Runs on CPU or NVIDIA CUDA GPU (PyTorch). GraphConv layers run in float64 to match the upstream Keras reference within tight numerical tolerance.

- Single-chain PDB input only for `variant="structure"`.
- Requires C-alpha atoms (`CA`) on standard residues.
- Raw per-term probabilities are not externally calibrated.

**Troubleshooting:**

- If `DEEPFRI_DATA is not configured for model inference` is raised, export `DEEPFRI_DATA` pointing to the directory containing the DeepFRI weights.
- If `Requested CUDA device 0 is unavailable`, use `device="cpu"` or `device="auto"`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/flatironinstitute/DeepFRI
- https://www.rcsb.org/structure/1S3P
- https://www.rcsb.org/structure/1UBI
```

### License

```yaml
data: Public 1S3P-A sequence from the DeepFRI example and 1UBI chain A from RCSB PDB
reference: https://github.com/flatironinstitute/DeepFRI
scope: Independent CSV reader and fixed PyTorch regressions for the eight DeepFRI checkpoints
upstream_software: BSD-3-Clause
weights: User-supplied local checkpoints. No model weights or converted tensors are distributed.
```

### Citation

```bibtex
@misc{deepfri,
  title = {DeepFRI},
  howpublished = {\url{https://github.com/flatironinstitute/DeepFRI}}
}
```
