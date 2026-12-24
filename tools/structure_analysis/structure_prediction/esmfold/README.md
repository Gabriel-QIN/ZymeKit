# ESMFold v1

Predicts single-chain protein 3D structures directly from sequence without MSAs using ESMFold v1, or summarizes B-factor pLDDT scores from an existing PDB file.

![ESMFold Banner](assets/banner.jpg)

## What It Does

**ESMFold v1** is an ultra-fast, single-sequence protein structure predictor that generates 3D atomic coordinates directly from a primary amino-acid sequence without constructing multiple sequence alignments (MSAs). By replacing database homology searches with a large pretrained protein language model, it runs orders of magnitude faster than MSA-based pipelines—making it ideal for high-throughput screening of *de novo* designs, metagenomic orphan enzymes, and mutant libraries.

**Supported operations in ZymeKit:**
- `operation='predict'`: predicts a single-chain PDB structure (`1–400` residues) along with `mean_plddt`, `per_residue_plddt`, and `ptm`.
- `operation='summarize_confidence'`: parses B-factor pLDDT confidence scores from an existing PDB text with configurable `atom_selection` (`ca` / `all`) and `scale` (`fraction` / `percent`).

**Scientific use cases:**
1. High-throughput single-sequence enzyme structure prediction with no MSA search bottleneck.
2. Rapid screening of *de novo* protein designs and point-mutation libraries.
3. Instant confidence auditing of existing ESMFold or ColabFold PDB files via B-factor parsing.

- **Inputs**: Single-chain amino acid sequence (`1–400` residues) for `operation='predict'`, or ASCII PDB text with `atom_selection` (`ca` / `all`) and `scale` (`fraction` / `percent`) for `operation='summarize_confidence'`.
- **Outputs**: Predicted PDB string, `mean_plddt`, `per_residue_plddt`, and `ptm` for `predict`; or `residues`, `atoms`, `atom_mean_plddt`, and `residue_mean_plddt` for `summarize_confidence`.

## How It Works

ESMFold v1 uses the 3B-parameter **ESM-2** protein language model to infer evolutionary and structural patterns directly from a single input sequence, eliminating external MSA generation entirely. Those learned residue and attention representations pass straight into a compact AlphaFold-2-style folding trunk and equivariant structure module to produce full-atom 3D coordinates and confidence metrics in a single forward pass. For existing PDB files, `summarize_confidence` aggregates atom- and residue-level B-factor pLDDT scores directly:

$$
\overline{\mathrm{pLDDT}}_{\mathrm{CA}} = \frac{1}{N_{\mathrm{res}}} \sum_{r=1}^{N_{\mathrm{res}}} s \cdot B_{r,\mathrm{CA}}, \quad s \in \{100, 1\}
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (verified passing in base Python 3.13 for `summarize_confidence`).
- **Model weights**: `facebook/esmfold_v1` (Hugging Face, required only for `operation='predict'`).
- **Key env vars**: `HF_HOME`, `HF_HUB_OFFLINE`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("esmfold", {"operation": "summarize_confidence", "atom_selection": "ca", "scale": "fraction", "device": "cpu"})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run esmfold --args '{"operation": "summarize_confidence", "atom_selection": "ca", "scale": "fraction", "device": "cpu"}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"operation": "summarize_confidence", "atom_selection": "ca", "scale": "fraction", "device": "cpu"})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/Biohub/esm-archive
- https://github.com/Biohub/esm-archive/tree/2b369911bb5b4b0dda914521b9475cad1656b2ac/esm/esmfold
- https://github.com/Biohub/esm-archive/blob/2b369911bb5b4b0dda914521b9475cad1656b2ac/LICENSE
- https://huggingface.co/facebook/esmfold_v1
- https://huggingface.co/facebook/esmfold_v1/blob/75a3841ee059df2bf4d56688166c8fb459ddd97a/README.md
- https://github.com/facebookresearch/esm
- https://doi.org/10.1126/science.ade2574
```

### License

```yaml
software: MIT
reference: https://github.com/Biohub/esm-archive/blob/2b369911bb5b4b0dda914521b9475cad1656b2ac/LICENSE
weights: MIT as identified in the reviewed model card. The legacy checkpoint revision remains unknown.
weights_reference: https://huggingface.co/facebook/esmfold_v1/blob/75a3841ee059df2bf4d56688166c8fb459ddd97a/README.md
data: No reference database is included in this entry.
redistribution: Include MIT copyright and permission notices when redistributing source. Review the checkpoint distribution separately.
```

### Citation

```bibtex
@misc{esmfold,
  title = {{ESMFold v1}},
  howpublished = {\url{https://github.com/Biohub/esm-archive/tree/2b369911bb5b4b0dda914521b9475cad1656b2ac/esm/esmfold}},
  note = {Source revision 2b369911bb5b4b0dda914521b9475cad1656b2ac}
}

@article{esmfold_paper,
  author = {Lin, Zeming and others},
  title = {{Evolutionary-scale prediction of atomic-level protein structure with a language model}},
  journal = {Science},
  year = {2023},
  doi = {10.1126/science.ade2574},
  url = {https://doi.org/10.1126/science.ade2574}
}
```
