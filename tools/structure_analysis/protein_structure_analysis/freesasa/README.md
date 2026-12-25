# FreeSASA

![FreeSASA Banner](assets/banner.jpg)

**FreeSASA** is an open-source C library and command-line tool for calculating the solvent-accessible surface area (SASA) of proteins and other biomolecules from 3D atomic coordinates. By decomposing total surface exposure into polar and apolar contributions, it provides quantitative readouts for buried interface analysis, hydrophobic patch detection, and residue solvent-exposure profiling.

FreeSASA models each atom $i$ as a sphere whose van der Waals radius $r_i$ (from ProtOr or NACCESS parameter sets) is expanded by a solvent probe radius $r_p$ (default $1.4\,\text{\AA}$ for water). Using either the Lee–Richards slice-integration algorithm or the Shrake–Rupley test-point algorithm, it computes the fraction of each expanded sphere unoccluded by neighboring atoms and sums areas across all atoms and polarity classes:

$$\text{SASA} = \sum_{i=1}^{N} 4\pi (r_i + r_p)^2 \frac{n_i^{\text{exposed}}}{n_i^{\text{total}}}$$

In enzyme discovery and engineering, FreeSASA is used to estimate buried surface area upon oligomerization or ligand binding, inspect polar versus apolar surface ratios to identify exposed hydrophobic patches affecting solubility or aggregation, and separate buried core residues from solvent-exposed positions prior to rational surface mutagenesis.

**In ZymeKit:** This wrapper runs local `freesasa` on inline PDB or mmCIF coordinate text (`file_format="pdb"` or `"mmcif"`) with configurable `algorithm` (`lee-richards` or `shrake-rupley`), `probe_radius`, `resolution`, `radii` (`protor` or `naccess`), `include_hetero`, `include_hydrogen`, `unknown`, `separate_models`, and `threads`, returning the native `report`, aggregate `area_angstrom2`, `atom_counts`, and `warnings`.

## Installation & Model Weights
On Linux x86-64, run `./install.sh --check` to check the active interpreter and FreeSASA 2.1.4 on `PATH`. This prints the version and runs the real calculations in [test_api.py](test_api.py). To install a dedicated Conda environment, set `HTTPS_PROXY` for downloads or set `CONDA_OFFLINE=true` with cached packages. Run these commands in the toolkit directory.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-freesasa}"
python example.py
```

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `freesasa`. Existing prefixes are tested offline and left unchanged.

The installer requests `freesasa-c=2.1.4` and Python 3.13. The Python code uses the standard library. The executable must support `--cif` for mmCIF input and threading for multi-threaded calls. No external checkpoint or reference database is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run freesasa --example
python zymekit.py run freesasa --file tools/structure_analysis/protein_structure_analysis/freesasa/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/protein_structure_analysis/freesasa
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
The CLI runs on CPU and needs a writable temporary directory. Both algorithms in the tested build accept up to 16 threads. Raising the resolution increases CPU work.

The value is a numerical estimate from the supplied coordinates. It depends on atom coverage and hydrogen representation. The API parses the standard FreeSASA log, which reports totals to two decimal places. Input size and numerical bounds are local API limits.

Run `./install.sh --check` in the intended environment. The Python bindings alone do not supply the CLI. For mmCIF, use `file_format="mmcif"` and ensure the file contains an `_atom_site` table. For HETATM-only input, enable `include_hetero` and inspect any atom-classification warnings. A missing report block, duplicate total or zero atom count raises an error.

## Sources & Citation

**Source**:
- https://freesasa.github.io/
- https://github.com/mittinatten/freesasa
- https://doi.org/10.12688/f1000research.7931.1

**License**: MIT

**Citation**:
```bibtex
@article{mitternacht2016freesasa,
  author = {Mitternacht, Simon},
  title = {{FreeSASA}: An open source {C} library for solvent accessible surface area calculations},
  journal = {F1000Research},
  volume = {5},
  pages = {189},
  year = {2016},
  doi = {10.12688/f1000research.7931.1}
}
```
