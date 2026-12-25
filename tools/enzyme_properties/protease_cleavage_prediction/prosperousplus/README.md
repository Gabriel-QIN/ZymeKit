# ProsperousPlus

![ProsperousPlus Banner](assets/banner.jpg)

**ProsperousPlus** is a machine-learning toolkit for predicting protease-specific cleavage sites across protein sequences using 110 pretrained MEROPS protease models. By combining multi-scheme sequence encodings with automated feature selection over substrate windows, it estimates cleavage probabilities across diverse protease families on CPU.

ProsperousPlus extracts sliding 8-mer (P4–P4') windows around each candidate scissile bond and encodes them with nine complementary sequence feature schemes (`WLS`, `IC50`, `AAF`, `PWM`, `PPM`, `NNS`, `KNN`, `BSI`, and `PAM`). For each MEROPS protease, automated feature selection $\mathcal{S}$ isolates the most discriminative physicochemical and positional features from $\mathbf{x} = [\mathbf{x}_{\text{WLS}};\, \mathbf{x}_{\text{IC50}};\, \dots;\, \mathbf{x}_{\text{PAM}}]$, which are scored by a trained PyCaret/scikit-learn or AODE classifier:

$$
P(\text{cleavage} \mid \mathbf{x}_{\mathcal{S}}) = f_{\text{AutoML}}(\mathbf{x}_{\mathcal{S}}) \in [0, 1]
$$

In enzyme discovery and engineering, ProsperousPlus is used to flag putative proteolysis liabilities in therapeutic or industrial enzymes, compare cleavage specificity profiles across MEROPS protease families, and guide stabilizing mutations around vulnerable surface loops.

**In ZymeKit:** This wrapper runs CPU-only pretrained ProsperousPlus models (`operation="predict"`) across 110 MEROPS proteases on a single protein sequence with optional protease selection, probability `threshold`, and `top_k` filtering. It also checks exported `results.csv` tables for duplicate or conflicting cleavage-site rows (`operation="inspect_report"`).

## Installation & Model Weights

Use the `zymeforge-prosperousplus` environment (PyCaret 2.3.10, scikit-learn 1.0.2, pandas 1.3.5, numpy 1.19.5):

```bash
./install.sh --check
```

Set `PROSPEROUSPLUS_DATA` to `/path/to/model_weights`, containing `DataProcessing.py`, `AODE.py`, `Scores.py`, and `finalModels/<protease>/`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run prosperousplus --example
python zymekit.py run prosperousplus --file tools/enzyme_properties/protease_cleavage_prediction/prosperousplus/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/protease_cleavage_prediction/prosperousplus
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/lifuyi774/ProsperousPlus
- https://doi.org/10.1093/bib/bbad372

**Citation**:
```bibtex
@misc{prosperousplus,
  title = {{ProsperousPlus}},
  howpublished = {\url{https://github.com/lifuyi774/ProsperousPlus}},
  doi = {10.1093/bib/bbad372}
}
```
