# OpenMM

![OpenMM Banner](assets/banner.jpg)

**OpenMM** is a high-performance, extensible molecular simulation toolkit designed for GPU-accelerated biomolecular modeling, energy minimization, and custom classical or machine-learning-potential molecular dynamics. It addresses the need for flexible, scriptable simulation engines capable of integrating molecular mechanics force fields and custom energy terms at scale.

OpenMM constructs an in-memory molecular topology from standard structure files such as PDB or PDBx/mmCIF, assigns force-field parameters, and integrates Newton's equations of motion $m_i \ddot{\mathbf{r}}_i = -\nabla_{\mathbf{r}_i} U(\mathbf{r})$ under a classical potential energy function combining bonded and nonbonded terms:

$$U(\mathbf{r}) = U_{\mathrm{bond}} + U_{\mathrm{angle}} + U_{\mathrm{torsion}} + \sum_{i<j}\left[4\varepsilon_{ij}\!\left(\left(\frac{\sigma_{ij}}{r_{ij}}\right)^{12} - \left(\frac{\sigma_{ij}}{r_{ij}}\right)^6\right) + \frac{q_i q_j}{4\pi\varepsilon_0 r_{ij}}\right]$$

In enzyme discovery and engineering, OpenMM is used to prepare solvated enzyme–substrate systems, relax designed or mutated structures, sample active-site dynamics, and evaluate free-energy perturbations across candidate variants.

**In ZymeKit:** This wrapper performs structure and topology inspection only: it parses inline PDB or PDBx/mmCIF text using OpenMM's `PDBFile` or `PDBxFile` reader, validates finite coordinates across all frames, and returns atom, chain, residue, bond, and frame counts along with one model's Cartesian bounds (`min_xyz`, `max_xyz`). It creates no simulation context and runs no molecular dynamics.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-openmm"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with OpenMM 8.6.0, Python 3.10.14.

openmm==8.6.0. No separate data directory is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run openmm --example
python zymekit.py run openmm --file tools/molecular_modeling/molecular_dynamics/openmm/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_dynamics/openmm
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline PDB or PDBx/mmCIF coordinate text. |
| `file_format` | `string` | no | `'pdb'` | Use PDBFile or PDBxFile, respectively. |
| `model` | `integer` | no | `1` | One-based index in file order for getPositions. |
| `length_unit` | `string` | no | `'angstrom'` | Length unit for all returned coordinates. |

| Output Field | Type | Description |
|---|---|---|
| `atoms` | `integer` | Atoms in the topology. |
| `chains` | `integer` | Chain objects, including repeated IDs. |
| `chain_ids` | `array` | Chain IDs in topology order, as interpreted by OpenMM. |
| `residues` | `integer` | Residues including solvent. |
| `bonds` | `integer` | Bonds assigned by OpenMM. |
| `frames` | `integer` | Number of coordinate frames. |
| `model` | `integer` | One-based index used for coordinate bounds. |
| `length_unit` | `string` | Length unit for all returned coordinates. |
| `min_xyz` | `array` | Minimum x, y and z values across selected coordinates. |
| `max_xyz` | `array` | Maximum x, y and z values across selected coordinates. |

## Limitations & Troubleshooting

Only one mmCIF data block is accepted. The reader creates no simulation context.

If an mmCIF file fails the PDB atom check, pass its text as `pdb` and set `file_format="mmcif"`. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources & Citation

**Source**:
- https://openmm.org/
- https://github.com/openmm/openmm
- https://doi.org/10.1021/acs.jpcb.3c06662

**License**: MIT (API, Reference and CPU), LGPL (CUDA and OpenCL)

**Citation**:
```bibtex
@article{eastman2024openmm,
  author = {Eastman, Peter and Galvelis, Raimondas and Pel{\'a}ez, Ra{\'u}l P. and others},
  title = {{OpenMM} 8: Molecular Dynamics Simulation with Machine Learning Potentials},
  journal = {The Journal of Physical Chemistry B},
  year = {2024},
  volume = {128},
  number = {1},
  pages = {109--116},
  doi = {10.1021/acs.jpcb.3c06662}
}
```
