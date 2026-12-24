# ProsperousPlus

## What It Does

ProsperousPlus predicts protease-specific cleavage sites across protein sequences using the 110 pretrained MEROPS protease models (PyCaret/scikit-learn classifiers and AODE models) over 8-mer P4–P4' sliding windows. It also preserves `operation="inspect_report"` for checking duplicate or conflicting rows in exported `results.csv` files.

- Screening enzyme substrates for putative protease cleavage liabilities.
- Comparing cleavage profiles across MEROPS protease families (e.g., `A01.001`, `C14.003`).
- Auditing exported ProsperousPlus `results.csv` tables for duplicate or conflicting labels.

## How It Works

ProsperousPlus (Li et al., *Bioinformatics* 2023) integrates multiple sequence encoding schemes (`WLS`, `IC50`, `AAF`, `PWM`, `PPM`, `NNS`, `KNN`, `BSI`, `PAM`) with automated machine-learning feature selection and classification to predict substrate cleavage sites.

ProsperousPlus concatenates multi-scheme sequence encodings $\mathbf{x} = [\mathbf{x}_{\text{WLS}};\, \mathbf{x}_{\text{IC50}};\, \dots;\, \mathbf{x}_{\text{PAM}}]$, applies automated feature selection $\mathcal{S}$, and outputs the cleavage-site probability:

$$
P(\text{cleavage} \mid \mathbf{x}_{\mathcal{S}}) = f_{\text{AutoML}}(\mathbf{x}_{\mathcal{S}}) \in [0, 1]
$$

**Upstream repository:** [https://github.com/lifuyi774/ProsperousPlus](https://github.com/lifuyi774/ProsperousPlus)

## Installation & Model Weights

Use the `zymeforge-prosperousplus` environment (PyCaret 2.3.10, scikit-learn 1.0.2, pandas 1.3.5, numpy 1.19.5):

```bash
./install.sh --check
```

Set `PROSPEROUSPLUS_DATA` to `/data2026/public/ZymeScientist/models/extended/sources/lifuyi774--ProsperousPlus`, containing `DataProcessing.py`, `AODE.py`, `Scores.py`, and `finalModels/<protease>/`.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/zymeforge-prosperousplus/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/extended/sources/lifuyi774--ProsperousPlus`

## Quickstart

Run `prosperousplus` through the unified `zyme_tools` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zyme_tools
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/examples/request.json").read_text()) if Path("tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/examples/request.json").exists() else {}
result = zyme_tools.run("prosperousplus", **request)
```

```bash
# Unified CLI (from repository root)
python3 zyme_tools.py run prosperousplus --input tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run ProsperousPlus cleavage prediction ('predict') or validate an exported CSV ('inspect_report'). |
| `sequence` | `string \| null` | No | `null` | Single protein amino-acid sequence (minimum 8 residues). |
| `protease` | `string` | No | `"A01.001"` | MEROPS protease identifier matching a directory under finalModels/ (e.g., 'A01.001'). |
| `top_k` | `integer \| null` | No | `10` | Maximum number of highest-scoring candidate cleavage sites to return. |
| `threshold` | `number \| null` | No | `null` | Optional minimum cleavage probability threshold filter. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | ProsperousPlus is CPU-only; explicit 'cuda' raises an error, 'auto' selects CPU. |
| `report` | `string \| null` | No | `null` | For operation='inspect_report': CSV with protease, sequence_id, position, prediction, and pro. |
| `reject_conflicts` | `boolean` | No | `false` | For operation='inspect_report': fail when a composite key has conflicting labels. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU-only deployment using the legacy `zymeforge-prosperousplus` Python 3.8 environment.

- CPU-only; CUDA is not supported.
- Scores reflect 8-mer local sequence motifs and do not model 3D structural accessibility.
- Does not invoke Redis or R visualization scripts.

- If `PROSPEROUSPLUS_DATA is not configured` is raised, export `PROSPEROUSPLUS_DATA`.
- If `Unknown protease` is raised, check the folder names under `$PROSPEROUSPLUS_DATA/finalModels`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/lifuyi774/ProsperousPlus
- https://doi.org/10.1093/bib/bbad372
```

### License

```yaml
data: unverified
redistribution: The reviewed repository contained no explicit top-level software license
  or README grant. Confirm authorization with the authors before redistributing code.
  Verify rights for serialized models, data and third-party components separately.
reference: https://github.com/lifuyi774/ProsperousPlus
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{prosperousplus,
  title = {ProsperousPlus},
  howpublished = {\url{https://github.com/lifuyi774/ProsperousPlus}}
}
```
