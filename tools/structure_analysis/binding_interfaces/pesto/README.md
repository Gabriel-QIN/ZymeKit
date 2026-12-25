# PeSTo

![PeSTo Banner](assets/banner.png)

**PeSTo** is a parameter-free geometric deep-learning method (Protein Structure Transformer) for predicting protein binding interfaces directly from 3D atomic coordinates across five interaction classes: proteins, DNA/RNA, ions, small-molecule ligands, and lipids. Because it operates directly on raw atom positions without hand-crafted surface meshes, voxel grids, or chemical descriptors, it runs rapidly across diverse folds and oligomeric states.

PeSTo applies an $SE(3)$-equivariant geometric Transformer directly to atomic point clouds, updating each atom's scalar features $s_i$ and directional vector features $\mathbf{v}_i \in \mathbb{R}^{3 \times c}$ from relative displacement vectors $\mathbf{r}_{ij} = \mathbf{r}_j - \mathbf{r}_i$ between spatial neighbors so predictions remain invariant to 3D rotations and translations. Atomic representations are pooled to the residue level and mapped through a sigmoid head to yield per-residue interface probabilities $p_{r,k}$:

$$p_{r,k} = \sigma\!\left(z_{r,k}\right) = \frac{1}{1 + \exp(-z_{r,k})}$$

In enzyme discovery and engineering, PeSTo is used to map protein–protein and oligomerization interfaces on experimental or predicted enzyme structures, screen surface patches for putative ligand, cofactor, ion, nucleic-acid, or lipid binding sites, and prioritize interface hotspots for mutagenesis.

**In ZymeKit:** This wrapper runs the local `PeSTo-i_v4_1` model with `operation="predict"` on an inline PDB structure (`pdb`, `top_k`, and `device` `cpu`/`cuda`/`auto`) to return `residue_count`, class summaries, and top-ranked binding sites (`top_sites`) across all five partner classes, or computes accuracy, MCC, and optional ROC AUC from `observed` labels and `probabilities` with `operation="evaluate_report"`.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run pesto --example
python zymekit.py run pesto --file tools/structure_analysis/binding_interfaces/pesto/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/binding_interfaces/pesto
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/LBM-EPFL/PeSTo
- https://doi.org/10.1038/s41467-023-37701-8

**License**: CC-BY-NC-SA-4.0

**Citation**:
```bibtex
@article{pesto_paper,
  author = {Krapp, Lucien F. and others},
  title = {{PeSTo}: parameter-free geometric deep learning for accurate prediction of protein binding interfaces},
  journal = {Nature Communications},
  year = {2023},
  doi = {10.1038/s41467-023-37701-8},
  url = {https://doi.org/10.1038/s41467-023-37701-8}
}
```
