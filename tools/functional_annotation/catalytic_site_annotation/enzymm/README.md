# EnzyMM

Search a single PDB structure against M-CSA catalytic site templates with EnzyMM 0.5.0 (Singularity) and return ranked motif residue assignments and summary counts. Original repository: <https://github.com/RayHackett/enzymm>.

![EnzyMM overview](assets/enzymm-abstract.png)

## What It Does

EnzyMM (Enzyme Motif Matcher) identifies conserved 3D catalytic site geometries by scanning protein structures against curated templates from the Mechanism and Catalytic Site Atlas (M-CSA). It builds on geometric subgraph matching (PyJess) paired with structural and functional scoring to pinpoint putative active-site residues even when overall sequence identity is low.

This toolkit searches a single protein PDB structure against M-CSA catalytic site templates using EnzyMM 0.5.0 (PyJess 0.10.1) inside a pinned Singularity container, returning ranked catalytic motif residue assignments alongside aggregate report counts.

**Scientific use cases:**

Annotate putative catalytic residues in solved or predicted enzyme structures, check whether structural models preserve conserved active-site geometry, or screen candidate folds for known M-CSA catalytic motifs.

- **Inputs:** `pdb`, `jobs`, `timeout`, `max_matches`, `only_predicted_correct`.

- **Outputs:** `model`, `atom_records`, `report_rows`, `distinct_templates`, `jobs`, `truncated`, `matches`.

## How It Works

EnzyMM matches 3D geometric templates derived from M-CSA against the query PDB structure using PyJess subgraph matching, evaluating candidate superpositions by RMSD, template completeness, and log E-value. Each reported hit records the template PDB ID, M-CSA entry, EC numbers, CATH annotations, predicted correctness score, and the exact matched query residues.

The adapter runs the pinned container image on the supplied structure file, parses the resulting match table, and summarizes both aggregate hit counts and the top ranked catalytic motif assignments.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("enzymm", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run enzymm --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_site_annotation/enzymm
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/RayHackett/enzymm
- https://github.com/RayHackett/enzymm/tree/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a
- https://github.com/RayHackett/enzymm/blob/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a/LICENSE
- https://doi.org/10.1002/pro.70744
- https://doi.org/10.1093/nar/gkx1012
- https://github.com/RayHackett/enzymm/blob/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a/CITATION.cff
- https://www.rcsb.org/structure/1UBI
upstream_images:
  overview: https://github.com/RayHackett/enzymm/blob/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a/docs/guide/images/enzymm-abstract.png
```

### License

```yaml
software: MIT (original source and EnzyMM 0.5.0 CLI notice)
weights: No separate weight license was verified.
data: The RCSB PDB 1UBI example is CC0. Review the terms of M-CSA reference material and container data independently.
redistribution: Preserve the MIT copyright and permission notices for source copies. Review the container, its dependencies and reference data separately.
artwork: No figure-specific grant was identified. Confirm rights before reproducing the graphical abstract.
reference: https://github.com/RayHackett/enzymm/blob/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a/LICENSE
```

### Citation

```bibtex
@misc{enzymm,
  title = {{EnzyMM}},
  howpublished = {\url{https://github.com/RayHackett/enzymm/tree/9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a}},
  note = {Source revision 9d1e44251f9ef2b385b7ce7ccbaeedc4d0c3192a}
}

@article{enzymm_paper,
  title = {{Investigating enzyme function by geometric matching of catalytic motifs}},
  author = {Hackett, Raymund E. and Riziotis, Ioannis G. and Larralde, Martin and Ribeiro, António J. M. and Zeller, Georg and Thornton, Janet M.},
  journal = {Protein Science},
  year = {2026},
  doi = {10.1002/pro.70744},
  url = {https://doi.org/10.1002/pro.70744}
}

@article{enzymm_mcsa,
  title = {{Mechanism and Catalytic Site Atlas (M-CSA): a database of enzyme reaction mechanisms and active sites}},
  author = {Ribeiro, António J. M. and others},
  journal = {Nucleic Acids Research},
  volume = {46},
  pages = {D618--D623},
  year = {2017},
  doi = {10.1093/nar/gkx1012},
  url = {https://doi.org/10.1093/nar/gkx1012}
}
```
