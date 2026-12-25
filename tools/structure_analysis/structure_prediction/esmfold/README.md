# ESMFold

![ESMFold Banner](assets/banner.jpg)

**ESMFold** is a single-sequence protein structure prediction model that infers atomic-level three-dimensional coordinates directly from a primary amino acid sequence without constructing multiple sequence alignments (MSAs). By replacing external homology database searches with a large pretrained protein language model, it delivers fast structure prediction for orphan sequences and high-throughput screening workflows.

ESMFold pairs the 3B-parameter ESM-2 protein language model with a compact folding trunk and equivariant structure module to generate full-atom 3D coordinates, per-residue pLDDT scores, and pTM in a single forward pass with optional trunk recycling. For saved PDB files storing pLDDT values in the B-factor column, confidence is summarized across $\mathrm{C}\alpha$ or all atoms on either a fraction or percentage scale:

$$
\overline{\mathrm{pLDDT}}_{\mathrm{CA}} = \frac{1}{N_{\mathrm{res}}} \sum_{r=1}^{N_{\mathrm{res}}} s \cdot B_{r,\mathrm{CA}}, \quad s \in \{100, 1\}
$$

In enzyme discovery and engineering, ESMFold enables high-throughput structural modeling of metagenomic enzyme candidates without MSA search bottlenecks, rapid screening of *de novo* designs and point-mutation libraries, and quick B-factor confidence auditing of predicted PDB models.

**In ZymeKit:** This wrapper runs local ESMFold v1 (`facebook/esmfold_v1`) with `operation="predict"` on a single-chain amino acid sequence (1–400 standard residues, optional `num_recycles` 0–4) on CPU or CUDA to return a PDB string, `mean_plddt`, `per_residue_plddt`, and `ptm`, or parses B-factor pLDDT statistics (`atom_selection` `ca` or `all`, `scale` `fraction` or `percent`) from inline PDB text with `operation="summarize_confidence"`.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (verified passing in base Python 3.13 for `summarize_confidence`).
- **Model weights**: `facebook/esmfold_v1` (Hugging Face, required only for `operation='predict'`).
- **Key env vars**: `HF_HOME`, `HF_HUB_OFFLINE`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esmfold --example
python zymekit.py run esmfold --file tools/structure_analysis/structure_prediction/esmfold/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/esmfold
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string (predict, summarize_confidence)` | No | `predict` | Run standalone ESMFold v1 folding ('predict') or summarize a saved PDB ('summarize_confidence'). |
| `sequence` | `string / null` | No | `null` | Single-chain protein sequence (1 to 400 standard amino acids) for operation='predict'. |
| `num_recycles` | `integer / null` | No | `null` | Optional number of ESMFold trunk recycles (0-4). Null uses model default. |
| `pdb` | `string / null` | No | `null` | ASCII PDB text for operation='summarize_confidence'. |
| `atom_selection` | `string (ca, all)` | No | `ca` | For operation='summarize_confidence': average over CA atoms or all atoms. |
| `scale` | `string (fraction, percent)` | No | `fraction` | For operation='summarize_confidence': B-factor scale in the input PDB. |
| `device` | `string (cpu, cuda, auto)` | No | `cpu` | Compute device. Explicit 'cuda' fails if unavailable; 'auto' selects CUDA when available. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `sequence_length` | `integer` |  |
| `mean_plddt` | `number` |  |
| `per_residue_plddt` | `array` |  |
| `ptm` | `number` |  |
| `pdb` | `string` |  |
| `residues` | `integer` |  |
| `atoms` | `integer` |  |
| `atom_mean_plddt` | `number` |  |
| `residue_mean_plddt` | `number` |  |
| `atom_selection` | `string` |  |

## Limitations & Troubleshooting

- `operation='predict'` is capped at 400 residues and requires `torch`, `transformers`, and downloaded `facebook/esmfold_v1` weights.
- Single-chain only; use AlphaFold 2/3, Boltz-2, or Chai-1 for multimers and ligands.
- `operation='summarize_confidence'` works offline with zero GPU/weight requirements.

## Sources & Citation

**Source**:
- https://github.com/Biohub/esm-archive
- https://huggingface.co/facebook/esmfold_v1
- https://doi.org/10.1126/science.ade2574

**License**: MIT

**Citation**:
```bibtex
@article{lin2023evolutionary,
  author = {Lin, Zeming and Akin, Halil and Rao, Roshan and Hie, Brian and Zhu, Zhongkai and Lu, Wenting and Smetanin, Nikita and Verkuil, Robert and Kabeli, Ori and Shmueli, Yaniv and dos Santos Costa, Allan and Fazel-Zarandi, Maryam and Sercu, Tom and Candido, Salvatore and Rives, Alexander},
  title = {Evolutionary-scale prediction of atomic-level protein structure with a language model},
  journal = {Science},
  year = {2023},
  volume = {379},
  number = {6637},
  pages = {1123--1130},
  doi = {10.1126/science.ade2574}
}
```
