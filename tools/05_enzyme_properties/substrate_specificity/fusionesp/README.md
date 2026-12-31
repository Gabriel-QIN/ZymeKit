# FusionESP

![FusionESP Banner](assets/banner.jpg)

**FusionESP** (FusionESP-1280) is a contrastive multimodal framework that predicts enzyme–substrate compatibility by projecting protein sequences and small-molecule substrates into a shared embedding space. Evaluating compatibility via cosine similarity on the unit hypersphere enables fast, structure-free screening without docking.

FusionESP-1280 encodes each enzyme sequence using mean-pooled layer-33 representations from `esm2_t33_650M_UR50D` (1,280 dimensions) and encodes each RDKit-canonicalized substrate SMILES using the pooler output of `MoLFormer-XL-both-10pct` (768 dimensions). A contrastive projection head with a shared 128-dimensional BatchNorm layer maps both modalities onto $\ell_2$-normalized embeddings $\mathbf{u}$ and $\mathbf{v}$, where compatibility is scored by cosine similarity and thresholded at $\tau = 0.5$:

$$
s(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u}^{\top} \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}, \qquad
\hat{y} = \mathbb{I}\!\left[s(\mathbf{u}, \mathbf{v}) \ge 0.5\right]
$$

In enzyme discovery and engineering, FusionESP is used for rapid virtual screening of candidate substrate panels against enzyme libraries, ranking putative substrates directly from sequence and SMILES strings, and prioritizing pairs for detailed kinetic or structural modeling.

**In ZymeKit:** This wrapper executes FusionESP-1280 inference (`operation="predict"`) using ESM-2 650M and MoLFormer-XL-both-10pct embeddings with the contrastive projection head to return cosine similarity and binary interaction decisions. It also validates threshold and label consistency in archived FusionESP JSON exports (`operation="inspect_report"`).

## Installation & Model Weights

Run `bash install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch`, `fair-esm`, `transformers`, `safetensors`, and `rdkit`, and `FUSIONESP_DATA` pointing to the `FusionESP` asset directory.

```bash
export FUSIONESP_DATA=/path/to/FusionESP
PYTHON_BIN=/path/to/python bash install.sh --check
python example.py
```

Set `FUSIONESP_DATA` to a directory containing:

- `verification/source/best_model.api.pt`
- `MoLFormer-XL-both-10pct/` (`config.json`, `tokenizer_config.json`, `vocab.json`, `modeling_molformer.py`, `configuration_molformer.py`, `tokenization_molformer.py`, `model.safetensors`)

The ESM-2 650M checkpoint (`esm2_t33_650M_UR50D.pt`) is located via `FUSIONESP_ESM`, inside `FUSIONESP_DATA`, or in a sibling `shared-esm/` directory. Required Python packages are listed in [requirements.txt](requirements.txt).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run fusionesp --example
python zymekit.py run fusionesp --file tools/enzyme_properties/substrate_specificity/fusionesp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/substrate_specificity/fusionesp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained FusionESP-1280 inference ('predict') or audit an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (1-5,499 residues). |
| `substrate` | `string` | No | — | Substrate SMILES string (canonicalized with RDKit before MoLFormer tokenization). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for FusionESP inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export with model 'FusionESP-1280' and score_type 'cosine_similarity'. |
| `tie_policy` | `strict` \| `inclusive` | No | `"strict"` | For operation='inspect_report': strict (> threshold) or inclusive (>= threshold) tie handling. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference works on standard Linux x86-64 hosts with sufficient RAM for ESM-2 650M (2.6 GB) and MoLFormer-XL (187 MB). A CUDA GPU accelerates encoding.

Protein sequences must be shorter than 5,500 residues. Substrates must be valid RDKit SMILES that fit within MoLFormer's maximum position embeddings.

Ensure `FUSIONESP_DATA` contains `verification/source/best_model.api.pt` and the complete `MoLFormer-XL-both-10pct/` directory. All Hugging Face loads use `local_files_only=True` and never make network requests. On Linux systems where system `libstdc++.so.6` is older than the Conda environment's RDKit build, `api.py` automatically preloads `lib/libstdc++.so.6`.

## Sources & Citation

**Source**:
- https://github.com/dzjxzyd/FusionESP_server_1280

**Citation**:
```bibtex
@misc{fusionesp,
  title = {{FusionESP}},
  howpublished = {\url{https://github.com/dzjxzyd/FusionESP_server_1280}}
}
```
