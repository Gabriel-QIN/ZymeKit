# DeepFRI

![DeepFRI Banner](assets/banner.jpg)

**DeepFRI** (Deep Functional Residue Identification) is a deep-learning framework for predicting Gene Ontology (GO) terms and Enzyme Commission (EC) numbers from protein sequences or 3D structures.

DeepFRI pairs pretrained protein language model sequence representations with either a sequence-only convolutional network (DeepCNN) or a Graph Convolutional Network (GraphConv) over the C-alpha residue contact graph across four label sets—CC (555 terms), BP (3,442 terms), MF (942 terms), and EC (1,376 classes). Each graph convolution layer updates residue features over the normalized adjacency matrix $\tilde{A} = A + I$:

$$H^{(\ell+1)} = \sigma\!\left(\tilde{D}^{-1/2} \tilde{A} \tilde{D}^{-1/2} H^{(\ell)} W^{(\ell)}\right)$$

before global pooling and sigmoid scoring for each functional term.

In enzyme discovery and engineering, DeepFRI enables joint GO and EC annotation from either amino acid sequences or structural models, allowing comparison between sequence-only and structure-aware predictions for uncharacterized enzymes.

**In ZymeKit:** This wrapper runs PyTorch-converted DeepFRI DeepCNN (`variant="sequence"`) and GraphConv (`variant="structure"`) models on user-supplied sequences or PDB chains (`operation="predict"`, default) for `cc`, `bp`, `mf`, or `ec` label sets on CPU or CUDA, and also supports `operation="predict_reference"` on bundled `1S3P-A`/`1UBI-A` fixtures and `operation="inspect_report"` for validating exported CSV reports.

## Installation & Model Weights

Use an environment containing PyTorch, h5py, and Biopython (for PDB parsing):

```bash
./install.sh --check
```

### Model Weights & Assets

Set `DEEPFRI_DATA` to the directory containing the official DeepFRI trained model pairs (`*.hdf5` and `*_model_params.json`), or pre-converted PyTorch `.pt` files (`deepfri_{cc,bp,mf,ec}.pt`, `deepfri_graph_{cc,bp,mf,ec}.pt`). All checkpoints and label tables are SHA-256 verified before inference.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run deepfri --example
python zymekit.py run deepfri --file tools/functional_annotation/function_and_ec_prediction/deepfri/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/deepfri
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

**Hardware:** Runs on CPU or NVIDIA CUDA GPU (PyTorch). GraphConv layers run in float64 to match the original Keras reference within tight numerical tolerance.

- Single-chain PDB input only for `variant="structure"`.
- Requires C-alpha atoms (`CA`) on standard residues.
- Raw per-term probabilities are not externally calibrated.

**Troubleshooting:**

- If `DEEPFRI_DATA is not configured for model inference` is raised, export `DEEPFRI_DATA` pointing to the directory containing the DeepFRI weights.
- If `Requested CUDA device 0 is unavailable`, use `device="cpu"` or `device="auto"`.

## Sources & Citation

**Source**:
- https://github.com/flatironinstitute/DeepFRI
- https://doi.org/10.1038/s41467-021-23303-9

**License**: BSD-3-Clause

**Citation**:
```bibtex
@article{gligorijevic2021deepfri,
  author = {Gligorijevi{\'c}, Vladimir and Renfrew, P. Douglas and Ko{\'s}cio{\l}ek, Tomasz and Leman, Julia Koehler and Berenberg, Daniel and Vatanen, Tommi and Chandler, Chris and Taylor, Bryn C. and Fisk, Ian M. and Vlamakis, Hera and Xavier, Ramnik J. and Knight, Rob and Cho, Kyunghyun and Bonneau, Richard},
  title = {Structure-based protein function prediction using graph convolutional networks},
  journal = {Nature Communications},
  year = {2021},
  volume = {12},
  number = {1},
  pages = {3168},
  doi = {10.1038/s41467-021-23303-9}
}
```
