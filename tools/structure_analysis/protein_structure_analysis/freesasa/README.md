# FreeSASA

Compute solvent-accessible surface area (SASA) of protein structures using the Shrake–Rupley or Lee–Richards algorithms.

## What It Does

**FreeSASA** is a fast, open-source C library and CLI for calculating the solvent-accessible surface area (SASA) of proteins and other biomolecules from 3D atomic coordinates. It accurately decomposes total surface exposure into polar and apolar contributions, providing essential quantitative readouts for buried interface analysis, hydrophobic patch detection, and selecting surface-exposed residues for solubility or stability mutagenesis.

**Supported operations in ZymeKit:**
- Accepts a PDB coordinate block and optional solvent probe radius, and returns total, polar, and apolar SASA values (along with optional per-residue or per-chain breakdowns).

**Scientific use cases:**
- Estimating buried surface area upon oligomerization or ligand/substrate binding.
- Inspecting polar versus apolar surface ratios to evaluate hydrophobic patch exposure.
- Filtering buried core versus solvent-exposed residues prior to rational surface engineering.

## How It Works

FreeSASA models each atom $i$ as a sphere whose van der Waals radius $r_i$ is expanded by the solvent probe radius $r_p$ (default $1.4\,\text{\AA}$ for water). Using either the Shrake–Rupley test-point algorithm or the Lee–Richards slice-integration algorithm, it computes the fraction of each expanded sphere that is not occluded by neighboring atoms. Summing the exposed surface areas across all atoms—and partitioning by atom polarity—yields total, polar, and apolar SASA values.

$$\text{SASA} = \sum_{i=1}^{N} 4\pi (r_i + r_p)^2 \frac{n_i^{\text{exposed}}}{n_i^{\text{total}}}$$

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
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("freesasa", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call freesasa --input tools/structure_analysis/protein_structure_analysis/freesasa/examples/request.json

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
The CLI runs on CPU and needs a writable temporary directory. Both algorithms in the tested build accept up to 16 threads. Raising the resolution increases CPU work.

The value is a numerical estimate from the supplied coordinates. It depends on atom coverage and hydrogen representation. The API parses the standard FreeSASA log, which reports totals to two decimal places. Input size and numerical bounds are local API limits.

Run `./install.sh --check` in the intended environment. The Python bindings alone do not supply the CLI. For mmCIF, use `file_format="mmcif"` and ensure the file contains an `_atom_site` table. For HETATM-only input, enable `include_hetero` and inspect any atom-classification warnings. A missing report block, duplicate total or zero atom count raises an error.

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://freesasa.github.io/
  - https://github.com/mittinatten/freesasa
  - https://doi.org/10.12688/f1000research.7931.1
  - https://www.rcsb.org/structure/1UBI
```

### License

```yaml
software: MIT (FreeSASA 2.1.4, verified with freesasa --version)
reference: https://github.com/mittinatten/freesasa
weights: not applicable
data: RCSB PDB entry 1UBI, including a local conversion to mmCIF
data_terms: https://www.rcsb.org/pages/policies
redistribution: Retain the MIT copyright and permission notices with distributed software.
```

### Citation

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
