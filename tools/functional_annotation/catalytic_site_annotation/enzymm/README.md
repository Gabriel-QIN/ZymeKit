# EnzyMM

![EnzyMM Banner](assets/banner.jpg)

**EnzyMM** (Enzyme Motif Matcher) is a structure-based annotation tool that identifies conserved 3D catalytic site geometries by scanning protein structures against curated active-site templates from the Mechanism and Catalytic Site Atlas (M-CSA).

Built on PyJess geometric subgraph matching, EnzyMM searches query 3D coordinates against M-CSA residue templates and evaluates candidate superpositions by RMSD, template completeness, log E-value, and a predicted-correctness classifier, reporting template PDB IDs, M-CSA entries, EC numbers, CATH annotations, and exact matched query residues.

In enzyme discovery and engineering, EnzyMM pinpoints putative catalytic residues in experimental or predicted structures even when overall sequence identity is low, verifying whether engineered or de novo folds preserve conserved active-site geometry.

**In ZymeKit:** This wrapper runs EnzyMM 0.5.0 (PyJess 0.10.1) inside a local Singularity container on a single ASCII PDB structure (submitting `ATOM` records only), returning aggregate hit counts and top-ranked catalytic motif residue assignments with optional `only_predicted_correct` and `max_matches` filtering.

## Installation & Model Weights

In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. Singularity CE must still be available on `PATH`. This script never creates a Python environment.

Install Singularity CE and point `ENZYMM_DATA` at the directory containing `enzymm-0.5.0.sif`. Alternatively set `ENZYMM_IMAGE` to the existing file and run `bash install.sh` to link it into the selected directory without copying it. The fallback location is `data/`.

With a selected local interpreter, run the checks from this directory.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Source verification

The optional `python source.py check` compares selected original documentation, metadata and utilities with the [source lock](source.lock.json). It checks `ENZYMM_SOURCE_DIR` when set and otherwise checks `upstream/`. This source directory is separate from `ENZYMM_DATA` and `ENZYMM_IMAGE`. A Git revision does not establish the identity of a container image.

### Model Weights & Assets

The tested image digest is `31c0d25abbee2a37666f8d908a1d67d2605439691751be5b5f439a8086fb12a2`. The adapter verifies this SHA-256 before execution. Tested with Singularity CE 4.0.0. The [requirements](requirements.txt) describe the Python dependencies (standard library only).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run enzymm --example
python zymekit.py run enzymm --file tools/functional_annotation/catalytic_site_annotation/enzymm/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_site_annotation/enzymm
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | Yes | `—` | Single ASCII PDB structure up to 500,000 characters. Only ATOM records are submitted. |
| `jobs` | `integer` | No | `1` | Number of EnzyMM worker processes passed as -j. |
| `timeout` | `integer` | No | `120` | Process timeout in seconds. |
| `max_matches` | `integer` | No | `50` | Maximum number of ranked catalytic motif matches to return. |
| `only_predicted_correct` | `boolean` | No | `False` | If true, filter returned matches to rows where EnzyMM predicted_correct is true. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `atom_records` | `integer` |  |
| `report_rows` | `integer` |  |
| `distinct_templates` | `integer` |  |
| `jobs` | `integer` |  |
| `truncated` | `boolean` |  |
| `matches` | `array` |  |

## Limitations & Troubleshooting

**Hardware:** Tested on a Linux x86-64 CPU using an existing environment and Singularity CE. No GPU is required.

Only single-model ASCII PDB inputs containing `ATOM` records up to 500,000 characters are accepted. EnzyMM searches the template library baked into the pinned 0.5.0 SIF image.

**Troubleshooting:**

A missing image, digest mismatch, nonzero exit or incomplete TSV header produces an error. Check the `singularity` executable on `PATH` and verify `ENZYMM_DATA` points to the directory containing `enzymm-0.5.0.sif`.

## Sources & Citation

**Source**:
- https://github.com/RayHackett/enzymm
- https://doi.org/10.1002/pro.70744
- https://doi.org/10.1093/nar/gkx1012

**License**: MIT

**Citation**:
```bibtex
@article{enzymm_paper,
  title = {Investigating enzyme function by geometric matching of catalytic motifs},
  author = {Hackett, Raymund E. and Riziotis, Ioannis G. and Larralde, Martin and Ribeiro, Ant{\'o}nio J. M. and Zeller, Georg and Thornton, Janet M.},
  journal = {Protein Science},
  year = {2026},
  doi = {10.1002/pro.70744},
  url = {https://doi.org/10.1002/pro.70744}
}

@article{enzymm_mcsa,
  title = {Mechanism and Catalytic Site Atlas ({M-CSA}): a database of enzyme reaction mechanisms and active sites},
  author = {Ribeiro, Ant{\'o}nio J. M. and others},
  journal = {Nucleic Acids Research},
  volume = {46},
  pages = {D618--D623},
  year = {2017},
  doi = {10.1093/nar/gkx1012},
  url = {https://doi.org/10.1093/nar/gkx1012}
}
```
