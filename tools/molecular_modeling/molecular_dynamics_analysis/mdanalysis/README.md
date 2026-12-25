# MDAnalysis

![MDAnalysis Banner](assets/banner.jpg)

**MDAnalysis** is an object-oriented Python library for reading, slicing, and analyzing molecular dynamics trajectories across a wide range of simulation file formats. It solves the problem of providing a unified, format-independent interface for atom selection, coordinate streaming, and quantitative structural analysis.

MDAnalysis loads structural topologies and trajectory streams into a unified `Universe` object, exposing NumPy-backed atomic coordinates and expressive selection queries across arbitrary frame slices. Given aligned coordinates $\mathbf{r}_i(t)$ and a reference frame $\mathbf{r}_i^{\mathrm{ref}}$ over $N$ selected atoms, standard trajectory metrics such as root-mean-square deviation (RMSD) and fluctuation (RMSF) are computed as:

$$\mathrm{RMSD}(t) = \sqrt{\frac{1}{N}\sum_{i=1}^{N}\bigl\|\mathbf{r}_i(t) - \mathbf{r}_i^{\mathrm{ref}}\bigr\|_2^2}, \qquad \mathrm{RMSF}_i = \sqrt{\frac{1}{T}\sum_{t=1}^{T}\bigl\|\mathbf{r}_i(t) - \bar{\mathbf{r}}_i\bigr\|_2^2}$$

In enzyme discovery and engineering, MDAnalysis is used to quantify active-site conformational stability, track catalytic-residue distances and substrate retention across trajectories, audit multi-model structural ensembles, and extract representative frames for downstream modeling.

**In ZymeKit:** This wrapper performs PDB trajectory inspection and slicing only: it loads inline PDB coordinate text into an `MDAnalysis.Universe`, validates finite coordinates across every frame, and returns atom, residue, and frame counts along with per-axis Cartesian bounds (`min_xyz`, `max_xyz`) over the requested zero-based frame slice.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run mdanalysis --example
python zymekit.py run mdanalysis --file tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_dynamics_analysis/mdanalysis
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://www.mdanalysis.org/
- https://github.com/MDAnalysis/mdanalysis
- https://doi.org/10.1002/jcc.21787

**License**: LGPL-3.0-or-later

**Citation**:
```bibtex
@article{michaud2011mdanalysis,
  author = {Michaud-Agrawal, Naveen and Denning, Elizabeth J. and Woolf, Thomas B. and Beckstein, Oliver},
  title = {{MDAnalysis}: A toolkit for the analysis of molecular dynamics simulations},
  journal = {Journal of Computational Chemistry},
  year = {2011},
  volume = {32},
  number = {10},
  pages = {2319--2327},
  doi = {10.1002/jcc.21787}
}
```
