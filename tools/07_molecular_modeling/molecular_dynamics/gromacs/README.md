# GROMACS

![GROMACS Banner](assets/banner.jpg)

**GROMACS** is a high-performance, open-source molecular dynamics simulation suite for modeling proteins, enzymes, lipids, nucleic acids, and ligand complexes across nanosecond-to-microsecond timescales. It addresses the computational challenge of running large-scale atomistic simulations efficiently on CPUs and GPUs while providing comprehensive trajectory preprocessing and validation utilities.

GROMACS computes interatomic forces $\mathbf{F}_i(t) = -\nabla_{\mathbf{r}_i} U(\mathbf{r}(t))$ from parameterized molecular mechanics force fields and propagates atomic positions and velocities using time-stepping schemes such as the leap-frog integrator:

$$\mathbf{v}_i\!\left(t + \tfrac{\Delta t}{2}\right) = \mathbf{v}_i\!\left(t - \tfrac{\Delta t}{2}\right) + \frac{\mathbf{F}_i(t)}{m_i}\,\Delta t, \qquad \mathbf{r}_i(t + \Delta t) = \mathbf{r}_i(t) + \mathbf{v}_i\!\left(t + \tfrac{\Delta t}{2}\right)\Delta t$$

Alongside its simulation engine, the `gmx` command-line suite provides diagnostic tools such as `gmx check` to audit coordinate, velocity, force, and periodic box records in structure and trajectory files.

In enzyme discovery and engineering, GROMACS is widely used to assess mutation stability, monitor catalytic-site geometry and water networks over time, evaluate substrate binding dynamics, and verify trajectory integrity before post-processing.

**In ZymeKit:** This wrapper performs coordinate-file validation only: it invokes `gmx check` on inline PDB or standard-width GRO text and returns the sanitized item table alongside atom, coordinate-frame, velocity-frame, force-frame, and periodic box-frame counts without running a molecular dynamics simulation.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-gromacs"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with GROMACS 2021.4 and 2026.3.

Python standard library and gmx on PATH. No separate data directory is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run gromacs --example
python zymekit.py run gromacs --file tools/molecular_modeling/molecular_dynamics/gromacs/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_dynamics/gromacs
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline PDB or standard-width GRO trajectory text. |
| `timeout` | `integer` | no | `60` | Maximum seconds per native command. |
| `file_format` | `string` | no | `'pdb'` | Choose the filename extension and frame parser used by gmx check -f. |

| Output Field | Type | Description |
|---|---|---|
| `report` | `string` | Native item table, excluding paths, titles and trailing quotes. |
| `coordinate_frames` | `array` | One entry for the supplied file. |
| `atoms` | `integer` | Number of atoms per frame. |
| `velocity_frames` | `integer` | Frames carrying velocities. |
| `force_frames` | `integer` | Frames carrying forces. |
| `box_frames` | `integer` | Frames carrying cell data. |

## Limitations & Troubleshooting

Only standard-width GRO and PDB text are supported. The operation executes no simulation.

If the selected prefix has no gmx executable, choose a prefix containing both Python and gmx. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources & Citation

**Source**:
- https://www.gromacs.org/
- https://doi.org/10.1016/j.softx.2015.06.001

**License**: LGPL-2.1-or-later

**Citation**:
```bibtex
@article{abraham2015gromacs,
  author = {Abraham, Mark James and Murtola, Teemu and Schulz, Roland and P{\'a}ll, Szil{\'a}rd and Smith, Jeremy C. and Hess, Berk and Lindahl, Erik},
  title = {{GROMACS}: High performance molecular simulations through multi-level parallelism from laptops to supercomputers},
  journal = {SoftwareX},
  year = {2015},
  volume = {1--2},
  pages = {19--25},
  doi = {10.1016/j.softx.2015.06.001}
}
```
