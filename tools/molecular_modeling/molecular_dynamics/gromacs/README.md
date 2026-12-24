# GROMACS

Read GROMACS frame counts for an existing PDB or GRO file with gmx check.

## What It Does

GROMACS is a high-performance, open-source molecular dynamics (MD) package widely used to simulate proteins, enzymes, membranes, and ligand complexes across nanosecond-to-microsecond timescales. Its optimized force-field kernels and rich command-line toolkit support both production simulation and systematic trajectory quality control.

In ZymeKit, this standalone API wraps `gmx check` to read and summarize frame counts for an existing PDB or GRO coordinate file. It checks coordinate and box record integrity without launching an MD simulation.

**Scientific use cases:**
- Confirming that a transferred or converted PDB/GRO file still contains the expected number of frames, coordinates, and periodic box records before further analysis.

## How It Works

The adapter validates the presence of frame records in the supplied file before invoking `gmx check -f`, then parses the output table while stripping temporary filesystem paths and startup banners.

### Classical MD integration

For reference, GROMACS propagates atomic coordinates $\mathbf{r}$ using the leap-frog integrator derived from the force field gradient $\mathbf{F}_i(t) = -\nabla_{\mathbf{r}_i} U(\mathbf{r}(t))$:

$$\mathbf{v}_i\!\left(t + \tfrac{\Delta t}{2}\right) = \mathbf{v}_i\!\left(t - \tfrac{\Delta t}{2}\right) + \frac{\mathbf{F}_i(t)}{m_i}\,\Delta t, \qquad \mathbf{r}_i(t + \Delta t) = \mathbf{r}_i(t) + \mathbf{v}_i\!\left(t + \tfrac{\Delta t}{2}\right)\Delta t$$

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/molecular_dynamics/gromacs/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("gromacs", **req)
```

```bash
python zymekit.py run gromacs --input tools/molecular_modeling/molecular_dynamics/gromacs/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_dynamics/gromacs
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The bundled [1UBI PDB file](examples/1ubi.pdb) contains ubiquitin from [RCSB PDB](https://www.rcsb.org/structure/1UBI), with Cartesian coordinates in ångströms.

The [GRO copy](examples/1ubi.gro) was converted locally with `gmx editconf`. GRO stores coordinates in nanometers with lower precision. Both files contain one coordinate frame and one box frame. The default format is `pdb`.

```bash
python example.py --format pdb
python example.py --format gro
```

```python
from api import run
from example import request

result = run(**request)
assert result["coordinate_frames"] == [1] and result["atoms"] == 683
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.gromacs.org/
```

### License

```yaml
data: 1UBI under the wwPDB CC0 data policy.
redistribution: Review original terms before distributing.
reference: https://www.gromacs.org/
software: LGPL-2.1-or-later
weights: Not used
```

### Citation

```bibtex
@misc{gromacs,
  title = {GROMACS},
  howpublished = {\url{https://www.gromacs.org/}}
}
```
