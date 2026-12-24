# OpenMM

Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM.

## What It Does

Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM. No simulation.

Compare topology counts and coordinate ranges after converting file formats.

## How It Works

OpenMM assigns bonds and builds a topology. Each topology chain is counted even when its identifier repeats.

### Molecular dynamics potential energy

OpenMM integrates Newton's equations of motion $m_i \ddot{\mathbf{r}}_i = -\nabla_{\mathbf{r}_i} U(\mathbf{r})$ under a classical force field potential:

$$U(\mathbf{r}) = U_{\mathrm{bond}} + U_{\mathrm{angle}} + U_{\mathrm{torsion}} + \sum_{i<j}\left[4\varepsilon_{ij}\!\left(\left(\frac{\sigma_{ij}}{r_{ij}}\right)^{12} - \left(\frac{\sigma_{ij}}{r_{ij}}\right)^6\right) + \frac{q_i q_j}{4\pi\varepsilon_0 r_{ij}}\right]$$

Upstream repository: [OpenMM](https://openmm.org/).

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

Run via the unified `zyme_tools` Python API, the `zyme_tools.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zyme_tools

req = json.loads(Path("tools/molecular_modeling/molecular_dynamics/openmm/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("openmm", **req)
```

```bash
python zyme_tools.py run openmm --input tools/molecular_modeling/molecular_dynamics/openmm/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_dynamics/openmm
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The bundled [1UBI PDB file](examples/1ubi.pdb) contains ubiquitin from [RCSB PDB](https://www.rcsb.org/structure/1UBI), with Cartesian coordinates in ångströms.

Gemmi 0.7.5 converted the PDB file to [PDBx/mmCIF](examples/1ubi.cif). Both encodings yield 608 bonds and two chain objects. The PDB chain IDs are A and A, while the mmCIF IDs are Axp and Axw. The default format is `pdb`.

```bash
python example.py --format pdb
python example.py --format mmcif
```

```python
from api import run
from example import request

result = run(**request)
assert result["atoms"] == 683 and result["bonds"] == 608
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://openmm.org/
```

### License

```yaml
data: >-
  The deposited 1UBI coordinates are available under CC0. The JSON request
  embeds the PDB file. Gemmi 0.7.5 converted that file to PDBx/mmCIF.
data_source: https://www.rcsb.org/structure/1UBI
data_policy: https://www.wwpdb.org/about/usage-policies
installed_distributions:
  openmm:
    license: MIT (API, Reference and CPU), LGPL (CUDA and OpenCL)
    version: 8.6.0
redistribution: Review upstream terms before distributing.
reference: https://openmm.org/
software: MIT (API, Reference and CPU), LGPL (CUDA and OpenCL)
weights: Not used
```

### Citation

```bibtex
@misc{openmm,
  title = {OpenMM},
  howpublished = {\url{https://openmm.org/}}
}
```
