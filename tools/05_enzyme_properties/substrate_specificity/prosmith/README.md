# ProSmith

![ProSmith Banner](assets/banner.jpg)

**ProSmith** is a multimodal Transformer framework for predicting enzyme–substrate interaction probabilities by enabling direct token-level cross-attention between protein residues and substrate SMILES tokens inside a shared network. Rather than compressing each molecule into a single fixed vector before interaction, it learns fine-grained associations between conserved sequence motifs and chemical substructures.

ProSmith extracts token-level protein embeddings $\mathbf{E} \in \mathbb{R}^{L_p \times 1280}$ from `esm1b_t33_650M_UR50S` (padded to 1,018 residues) and token-level SMILES representations $\mathbf{S} \in \mathbb{R}^{L_s \times 600}$ from `DeepChem/ChemBERTa-77M-MTR` (600-dimensional MLM logits, padded to 256 tokens). Both sequences are projected into a shared 768-dimensional space and concatenated inside a 6-layer multimodal Transformer (`MM_TN`) trained on the ESP binary enzyme–substrate dataset, whose final `[CLS]` representation $\mathbf{h}_{\text{CLS}}$ yields the interaction probability:

$$
P(\text{interact} \mid \mathbf{E}, \mathbf{S}) = \sigma\!\left(\mathbf{w}^{\top} \mathbf{h}_{\text{CLS}} + b\right) = \frac{1}{1 + e^{-(\mathbf{w}^{\top} \mathbf{h}_{\text{CLS}} + b)}}
$$

In enzyme discovery and engineering, ProSmith is used to score candidate enzyme–substrate pairs directly from sequence and SMILES strings, rank enzyme libraries against target substrates before wet-lab characterization, and complement late-fusion specificity predictors.

**In ZymeKit:** This wrapper executes pretrained ProSmith inference (`operation="predict"`) using ESM-1b, ChemBERTa-77M-MTR, and the 6-layer `MM_TN` ESP checkpoint from a protein sequence and substrate SMILES. It also supports offline auditing of exported ProSmith JSON prediction tables for duplicate IDs and score dispersion (`operation="inspect_report"`).

## Installation & Model Weights

Run `bash install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch`, `fair-esm`, and `transformers`, and `PROSMITH_DATA` pointing to the directory containing `ProSmith/` and `CLEAN/esm/`.

```bash
export PROSMITH_DATA=/path/to/models/active
PYTHON_BIN=/path/to/python bash install.sh --check
python example.py
```

Set `PROSMITH_DATA` to a directory containing:

- `ProSmith/files/data 2/training_data/ESP/saved_model/ESP_2gpus_bs48_1e-05_layers6.txt.pkl`
- `CLEAN/esm/esm1b_t33_650M_UR50S.pt`
- `ProSmith/hf_cache` (offline Hugging Face cache for `DeepChem/ChemBERTa-77M-MTR`)

Required Python packages are listed in [requirements.txt](requirements.txt). No external repository checkout is required at inference time.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run prosmith --example
python zymekit.py run prosmith --file tools/enzyme_properties/substrate_specificity/prosmith/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/substrate_specificity/prosmith
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained ProSmith inference ('predict') or audit an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (truncated to 1,018 residues for ESM-1b encoding). |
| `substrate` | `string` | No | — | Substrate SMILES string (tokenized by ChemBERTa-77M-MTR, truncated to 256 tokens). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for ProSmith inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export containing a predictions array of {protein_id, score}. |
| `sample_sd` | `boolean` | No | `false` | For operation='inspect_report': use sample standard deviation instead of population standard deviation. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference works on standard Linux x86-64 hosts with sufficient RAM for the ESM-1b (650M), ChemBERTa-77M-MTR, and ProSmith MM_TN checkpoints. A CUDA GPU significantly accelerates inference.

Protein sequences longer than 1,018 residues and SMILES token sequences longer than 256 tokens are truncated before entering the multimodal Transformer.

Ensure `PROSMITH_DATA` contains `ProSmith/files/data 2/training_data/ESP/saved_model/ESP_2gpus_bs48_1e-05_layers6.txt.pkl`, `CLEAN/esm/esm1b_t33_650M_UR50S.pt`, and `ProSmith/hf_cache`. All Hugging Face loads use `local_files_only=True` and never make network requests.

## Sources & Citation

**Source**:
- https://github.com/AlexanderKroll/ProSmith
- https://doi.org/10.5281/zenodo.10986299

**License**: MIT

**Citation**:
```bibtex
@misc{prosmith,
  author = {Kroll, Alexander and others},
  title = {A multimodal transformer network for protein-small molecule interactions enhances predictions of drug-target affinities and enzyme substrates},
  howpublished = {\url{https://github.com/AlexanderKroll/ProSmith}},
  note = {Data and weights: Zenodo DOI 10.5281/zenodo.10986299}
}
```
