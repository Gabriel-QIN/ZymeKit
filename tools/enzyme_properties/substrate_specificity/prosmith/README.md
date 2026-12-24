# ProSmith

## What It Does

Predict enzyme-substrate compatibility probabilities using the pretrained ProSmith multimodal Transformer (ESM-1b + ChemBERTa-77M-MTR + 6-layer MM_TN ESP checkpoint), or audit an exported ProSmith JSON report with `operation="inspect_report"`.

Score candidate enzyme-substrate pairs from protein sequences and substrate SMILES strings, rank enzymes against a substrate, or audit exported ProSmith prediction tables for duplicate IDs and score dispersion.

## How It Works

ProSmith fuses per-residue protein embeddings from `esm1b_t33_650M_UR50S` (1,280-D, padded to 1,018 residues) with token-level SMILES representations from `DeepChem/ChemBERTa-77M-MTR` (600-D MLM logits, padded to 256 tokens) inside a 6-layer multimodal Transformer (`MM_TN`, hidden dimension 768) trained on the ESP binary enzyme-substrate interaction dataset.

ProSmith projects token-level protein embeddings $\mathbf{E} \in \mathbb{R}^{L_p \times 1280}$ and SMILES logits $\mathbf{S} \in \mathbb{R}^{L_s \times 600}$ into a shared 768-D space inside the multimodal Transformer (`MM_TN`). The final CLS representation yields the interaction probability:

$$
P(\text{interact} \mid \mathbf{E}, \mathbf{S}) = \sigma\!\left(\mathbf{w}^{\top} \mathbf{h}_{\text{CLS}} + b\right) = \frac{1}{1 + e^{-(\mathbf{w}^{\top} \mathbf{h}_{\text{CLS}} + b)}}
$$

**Upstream repository:** [https://github.com/AlexanderKroll/ProSmith](https://github.com/AlexanderKroll/ProSmith)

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

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active`

## Quickstart

Run `prosmith` through the unified `zyme_tools` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zyme_tools
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/substrate_specificity/prosmith/examples/request.json").read_text()) if Path("tools/enzyme_properties/substrate_specificity/prosmith/examples/request.json").exists() else {}
result = zyme_tools.run("prosmith", **request)
```

```bash
# Unified CLI (from repository root)
python3 zyme_tools.py run prosmith --input tools/enzyme_properties/substrate_specificity/prosmith/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/AlexanderKroll/ProSmith
- https://github.com/AlexanderKroll/ProSmith/tree/d051e1379c3e5bb2062112321be13e7228b7fab0
- https://github.com/AlexanderKroll/ProSmith/blob/d051e1379c3e5bb2062112321be13e7228b7fab0/README.md
- https://github.com/AlexanderKroll/ProSmith/blob/d051e1379c3e5bb2062112321be13e7228b7fab0/LICENSE
```

### License

```yaml
data: unverified
redistribution: The upstream MIT License carries a 2023 copyright notice for AlexanderKroll.
  Preserve the copyright and permission notices with copies. Review the separate research
  archive, model files and external dependencies under their own terms.
reference: https://github.com/AlexanderKroll/ProSmith/blob/d051e1379c3e5bb2062112321be13e7228b7fab0/LICENSE
software: MIT
weights: unverified
```

### Citation

```bibtex
@misc{prosmith,
  title = {{ProSmith}},
  howpublished = {\url{https://github.com/AlexanderKroll/ProSmith/tree/d051e1379c3e5bb2062112321be13e7228b7fab0}},
  note = {Software repository AlexanderKroll/ProSmith, revision d051e1379c3e5bb2062112321be13e7228b7fab0}
}

@misc{prosmith_manuscript,
  title = {A multimodal transformer network for protein-small molecule interactions enhances predictions of drug-target affinities and enzyme substrates},
  note = {Manuscript title as given in the {ProSmith} repository README},
  howpublished = {\url{https://github.com/AlexanderKroll/ProSmith/blob/d051e1379c3e5bb2062112321be13e7228b7fab0/README.md}}
}
```
