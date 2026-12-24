# MDAnalysis

Check all models of an existing PDB trajectory with MDAnalysis.

## What It Does

Check all models of an existing PDB trajectory with MDAnalysis. Return coordinate bounds for a frame slice.

Compare the number of complete frames with the number retained by a slice.

## How It Works

The reader checks every coordinate frame and reduces only the selected positions to per-axis minima and maxima.

### Trajectory RMSD and RMSF

Given coordinates $\mathbf{r}_i(t)$ aligned to a reference frame $\mathbf{r}_i^{\mathrm{ref}}$ over $N$ selected atoms, MDAnalysis computes root-mean-square deviation (RMSD) and fluctuation (RMSF):

$$\mathrm{RMSD}(t) = \sqrt{\frac{1}{N}\sum_{i=1}^{N}\bigl\|\mathbf{r}_i(t) - \mathbf{r}_i^{\mathrm{ref}}\bigr\|_2^2}, \qquad \mathrm{RMSF}_i = \sqrt{\frac{1}{T}\sum_{t=1}^{T}\bigl\|\mathbf{r}_i(t) - \bar{\mathbf{r}}_i\bigr\|_2^2}$$

Upstream repository: [MDAnalysis](https://www.mdanalysis.org/).

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-mdanalysis"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with MDAnalysis 2.11.0, Python 3.13.12.

mdanalysis==2.11.0. No separate data directory is required.

## Quickstart

Run via the unified `zyme_tools` Python API, the `zyme_tools.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zyme_tools

req = json.loads(Path("tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("mdanalysis", **req)
```

```bash
python zyme_tools.py run mdanalysis --input tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The bundled [1UBI PDB file](examples/1ubi.pdb) contains ubiquitin from [RCSB PDB](https://www.rcsb.org/structure/1UBI), with Cartesian coordinates in ångströms.

The bundled file has one frame, 157 residues and 683 atoms.

```python
from api import run
from example import request

result = run(**request)
assert result["selected_frames"] == result["frames"] == 1 and result["atoms"] == 683
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline PDB coordinate text. |
| `start` | `integer` | no | `0` | Inclusive zero-based first frame. |
| `stop` | `integer / null` | no | `None` | Exclusive stop index. Omit to include the last frame. |
| `stride` | `integer` | no | `1` | Frame spacing from start. |
| `length_unit` | `string` | no | `'angstrom'` | Length unit for all returned coordinates. |

| Output Field | Type | Description |
|---|---|---|
| `atoms` | `integer` | Atoms per frame. |
| `residues` | `integer` | Residues in the topology. |
| `frames` | `integer` | All frames in the trajectory. |
| `selected_frames` | `integer` | Frames included in coordinate bounds. |
| `length_unit` | `string` | Length unit for all returned coordinates. |
| `min_xyz` | `array` | Minimum x, y and z values across selected coordinates. |
| `max_xyz` | `array` | Maximum x, y and z values across selected coordinates. |

## Limitations & Troubleshooting

A malformed frame invalidates the file even when the slice excludes it. Atom ordering must remain consistent.

For a slice beyond the trajectory, omit `stop` and choose a zero-based start below the total frame count. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.mdanalysis.org/
```

### License

```yaml
data: 1UBI under the wwPDB CC0 data policy.
installed_distributions:
  mdanalysis:
    license: LGPL-3.0-or-later
    version: 2.11.0
redistribution: Review upstream terms before distributing.
reference: https://www.mdanalysis.org/
software: LGPL-3.0-or-later
weights: Not used
```

### Citation

```bibtex
@misc{mdanalysis,
  title = {MDAnalysis},
  howpublished = {\url{https://www.mdanalysis.org/}}
}
```
