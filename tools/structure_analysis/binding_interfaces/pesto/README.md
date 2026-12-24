# PeSTo

![PeSTo Banner](assets/banner.png)

Predict protein binding interfaces (and evaluate archived binary classification reports) using an SE(3)-equivariant geometric Transformer.

## What It Does

**PeSTo** (Protein Structure Transformer) is a parameter-free, geometry-first deep-learning method for predicting protein binding interfaces directly from 3D atomic coordinates—covering protein–protein, protein–nucleic acid, protein–lipid, protein–ion, and protein–ligand interactions. Because it operates directly on raw atom positions without hand-crafted surface meshes, voxel grids, or chemical descriptors, it runs rapidly and generalizes well across diverse folds and oligomeric states, making it useful for hotspot discovery and interface annotation on experimental or predicted enzyme structures.

**Supported operations in ZymeKit:**
- `operation="predict"`: takes a protein structure and returns residue-level binding-interface probabilities.
- `operation="evaluate_report"`: computes binary classification metrics (accuracy, MCC, and ROC AUC) on archived label/probability reports.

**Scientific use cases:**
- Mapping protein–protein and oligomerization interfaces on experimental or predicted structures.
- Screening surface patches for potential ligand, ion, nucleic-acid, or lipid binding sites.
- Auditing archived binary interface prediction exports with reproducible classification metrics.

## How It Works

PeSTo applies an $SE(3)$-equivariant geometric Transformer directly to atomic point clouds, updating each atom's scalar features $s_i$ and directional vector features $\mathbf{v}_i \in \mathbb{R}^{3 \times c}$ from relative displacement vectors $\mathbf{r}_{ij} = \mathbf{r}_j - \mathbf{r}_i$ between spatial neighbors. Equivariance ensures that predicted interface probabilities remain strictly invariant to arbitrary 3D rotations and translations of the input structure. Atomic representations are pooled to the residue level and mapped through a sigmoid head to yield per-residue interface probabilities $p_{r,k}$; separately, `evaluate_report` computes accuracy, MCC, and ROC AUC from archived binary labels and scores.

$$p_{r,k} = \sigma\!\left(z_{r,k}\right) = \frac{1}{1 + \exp(-z_{r,k})}$$

## Installation & Model Weights
With `TOOL_PREFIX` set, both `bash install.sh` and `bash install.sh --check` use Python from that prefix. Relative prefixes resolve from the calling directory. Existing prefixes are checked without package downloads. Use a new prefix for installation if dependencies are missing. Without a prefix, `--check` uses `PYTHON_BIN`.

For permitted noncommercial use, set `PESTO_DATA` to the complete local PeSTo checkout containing `src/scoring.py` with SHA-256 `a9367a8bff39278d53d6414ede38a905d86efbe4d5b06aeabfc5acd73bbc2e6a`. The optional [source inventory](source.lock.json) includes this exact file. Use `export PESTO_DATA="$PWD/original"` after installing the selected sources. Reuse the installed Python dependencies or set HTTPS_PROXY and run `bash install.sh` to create a Conda environment under TOOL_PREFIX or ~/.conda/envs/enzyme-pesto. Activate that prefix before running Python.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

**Separate source inventory**

Use Python 3.10+ for `python source.py check`. Set `PESTO_SOURCE_DIR` to check an existing source directory. The default is `upstream/`. If that managed directory is missing, `python source.py install` stages the files in [source.lock.json](source.lock.json) from the configured checkout. With `PESTO_SOURCE_DIR` unset, installation uses Git 2.34+ and the configured HTTPS proxy. Review the noncommercial terms first. This command handles declared source files only and excludes original trained models and datasets. The optional source-only installer is available with `bash install.sh --source` and `bash install.sh --check-source`.

The [report dependencies](requirements.txt) are separate from the prediction runtime. No checkpoint is deserialized.

The old manifest lists one `model_ckpt.pt` and no database snapshot. The file name does not establish the checkpoint version, integrity or rights for redistribution.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("pesto", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call pesto --input tools/structure_analysis/binding_interfaces/pesto/examples/request.json

# 3. Standalone api.py (from this tool directory)
python api.py < examples/request.json

# 4. Interactive notebook
jupyter notebook example.ipynb
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | See `schema.json` |

| Output Field | Type | Description |
|---|---|---|
| `result` | object | Tool-specific result payload; see `schema.json` |

## Limitations & Troubleshooting
Report calculations ran on Linux x86-64 with CPU and NVIDIA A100 execution using PyTorch 2.11.0+cu128. GPU execution requires a CUDA build of PyTorch, a compatible driver and a visible GPU.

The reader evaluates archived results only. It cannot infer an interface, identify residues or predict binding.

When CUDA is unavailable, `device="cuda"` raises a `ValueError` in `run` and returns `ok=false` in `call`. Use `auto` to allow a CPU fallback.

Check the field names, numeric data and units against the example. A report with missing required values must be repaired at the source.

If the historical catalog points to a cofactor operation, check the original adapter identifier before merging records. An original PeSTo source revision does not prove compatibility with that operation.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/LBM-EPFL/PeSTo
- https://github.com/LBM-EPFL/PeSTo/tree/ba651aa29aaa839d0ee2c458dee90ca1f934d90a
- https://github.com/LBM-EPFL/PeSTo/blob/ba651aa29aaa839d0ee2c458dee90ca1f934d90a/LICENSE
- https://doi.org/10.1038/s41467-023-37701-8
upstream_images:
  summary: https://github.com/LBM-EPFL/PeSTo/blob/ba651aa29aaa839d0ee2c458dee90ca1f934d90a/img/pesto_summary.png
```

### License

```yaml
software: CC-BY-NC-SA-4.0
reference: https://github.com/LBM-EPFL/PeSTo/blob/ba651aa29aaa839d0ee2c458dee90ca1f934d90a/LICENSE
weights: No independent permissive checkpoint license was verified.
data: Review dataset and third-party component permissions separately.
redistribution: The repository license requires attribution and limits use to noncommercial purposes. Share adapted material under the applicable ShareAlike terms.
artwork: Confirm the rights for the selected illustration before reproducing it.
```

### Citation

```bibtex
@misc{pesto,
  title = {{PeSTo}},
  howpublished = {\url{https://github.com/LBM-EPFL/PeSTo/tree/ba651aa29aaa839d0ee2c458dee90ca1f934d90a}},
  note = {Source revision ba651aa29aaa839d0ee2c458dee90ca1f934d90a}
}

@article{pesto_paper,
  author = {Krapp, Lucien F. and others},
  title = {{PeSTo: parameter-free geometric deep learning for accurate prediction of protein binding interfaces}},
  journal = {Nature Communications},
  year = {2023},
  doi = {10.1038/s41467-023-37701-8},
  url = {https://doi.org/10.1038/s41467-023-37701-8}
}
```
