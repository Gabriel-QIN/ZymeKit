# PLIP

![PLIP Banner](assets/banner.jpg)

**PLIP** is an automated Protein–Ligand Interaction Profiler that detects and characterizes non-covalent interactions in 3D biomolecular complexes. It solves the problem of systematically identifying binding-site contacts—including hydrogen bonds, hydrophobic contacts, salt bridges, $\pi$-stacking, $\pi$-cation interactions, halogen bonds, water bridges, and metal coordination—directly from atomic coordinates.

Starting from a 3D PDB complex structure, PLIP perceives chemical connectivity and functional groups via Open Babel, isolates ligands and surrounding binding-site residues, and evaluates geometric distance and angular thresholds for each interaction class. For a hydrogen bond between donor $D$, hydrogen $H$, and acceptor $A$, contacts satisfy:

$$d(D, A) \le d_{\max}, \qquad \theta(D\text{--}H\text{--}A) = \arccos\!\left(\frac{\mathbf{v}_{HD}\cdot\mathbf{v}_{HA}}{\|\mathbf{v}_{HD}\|\,\|\mathbf{v}_{HA}\|}\right) \ge \theta_{\min}$$

Detected binding sites and atom-level contacts are exported as structured XML reports.

In enzyme discovery and engineering, PLIP is used to map substrate-, cofactor-, and inhibitor-recognition contacts across crystal structures, docked poses, and designed active sites, helping researchers verify catalytic geometry and compare interaction networks across variants.

**In ZymeKit:** This wrapper runs PLIP locally on a single requested model from inline PDB text, parses the generated XML report, and returns aggregate summary counts (`binding_sites` and total `interaction_count`) alongside report metadata (`version` and `model`).

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-plip"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with PLIP 3.0.1, Python 3.10.14.

The [requirements file](requirements.txt) contains Conda Forge specifications for `conda create --file`. Use the supplied installer to resolve them.

The Conda specification pins Open Babel 3.1.1 alongside PLIP. The XML reader returns counts for the supplied coordinates.

plip==3.0.1 and plip on PATH. No separate data directory is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run plip --example
python zymekit.py run plip --file tools/molecular_modeling/molecular_interactions/plip/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_interactions/plip
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline ASCII PDB text. Multiple models must have distinct numbers. |
| `timeout` | `integer` | no | `60` | Maximum seconds per native command. |
| `model` | `integer` | no | `1` | PDB model serial passed to --model. A file without MODEL blocks contains model 1. |
| `max_threads` | `integer` | no | `1` | Maximum concurrent site analyses passed to --maxthreads. |

| Output Field | Type | Description |
|---|---|---|
| `version` | `string` | PLIP version string in the XML report. |
| `model` | `string` | PDB model serial recorded by PLIP. |
| `binding_sites` | `integer` | Number of bindingsite elements. |
| `interaction_count` | `integer` | Number of interaction records across all reported sites. |

## Limitations & Troubleshooting

The result contains totals only. A zero count is valid for a complete report.

If the requested model is absent, inspect the MODEL records for the actual serial. For the bundled file use `model=1`. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources & Citation

**Source**:
- https://github.com/pharmai/plip
- https://doi.org/10.1093/nar/gkab294

**License**: GPL-2.0-only

**Citation**:
```bibtex
@article{adasme2021plip,
  author = {Adasme, Melissa F. and Linnemann, Katja L. and Bolz, Sarah Naomi and Kaiser, Florian and Salentin, Sebastian and Haupt, V. Joachim and Schroeder, Michael},
  title = {{PLIP} 2021: expanding the scope of the protein--ligand interaction profiler to {DNA} and {RNA}},
  journal = {Nucleic Acids Research},
  year = {2021},
  volume = {49},
  number = {W1},
  pages = {W530--W534},
  doi = {10.1093/nar/gkab294}
}
```
