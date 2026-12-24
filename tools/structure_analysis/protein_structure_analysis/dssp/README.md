# DSSP

![DSSP Banner](assets/banner.jpg)

Assign residue-level secondary structure from backbone geometry and hydrogen-bonding patterns using `mkdssp`.

## What It Does

**DSSP** (Define Secondary Structure of Proteins, executed via `mkdssp`) is the long-standing reference standard for assigning residue-level secondary structure from 3D protein backbone coordinates. By detecting canonical hydrogen-bonding patterns directly from atomic geometry, it produces reproducible 8-state annotations (`H`, `B`, `E`, `G`, `I`, `P`, `T`, `S`) used across structural biology, fold comparison, and downstream machine-learning feature pipelines.

**Supported operations in ZymeKit:**
- Accepts a fixed-width PDB coordinate string and optional `min_pp_stretch`, and returns the full classic DSSP report, per-residue annotation lines, residue count, and per-code secondary-structure counts.

**Scientific use cases:**
- Checking secondary-structure composition (alpha-helix, beta-sheet, turn, coil) of experimental or predicted enzyme models.
- Annotating precise helix and strand boundaries for domain truncation or loop-engineering designs.
- Detecting polyproline-II helix stretches via the configurable `min_pp_stretch` threshold.

## How It Works

DSSP locates backbone amide–carbonyl hydrogen bonds using the Kabsch–Sander electrostatic interaction energy $E$ between partial charges on the `C=O` and `N-H` groups, accepting a hydrogen bond when $E < -0.5\,\text{kcal/mol}$. Based on repeating patterns of these hydrogen bonds—such as $i \to i+4$ turns for $\alpha$-helices and parallel or antiparallel bridges for $\beta$-sheets—it assigns one of eight standard secondary-structure codes (`H`, `B`, `E`, `G`, `I`, `P`, `T`, `S`) to each residue.

$$E = q_1 q_2 \left(\frac{1}{r_{ON}} + \frac{1}{r_{CH}} - \frac{1}{r_{OH}} - \frac{1}{r_{CN}}\right) \cdot f$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `mkdssp`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64 with an existing DSSP 4 installation, run `./install.sh --check` to locate `mkdssp`, print its version and run the regression. New environments use `dssp=4.5.6`. For an offline installation with all packages cached, run `CONDA_OFFLINE=true ./install.sh`. Online installation requires `HTTPS_PROXY` or `https_proxy`. The offline regression used Python 3.13.12. If Conda selects an uncached Python release, set `CONDA_PINNED_PACKAGES="python=3.13.12"` for that invocation.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-dssp}"
python test_api.py
```

The installer requests `dssp=4.5.6` and Python 3.13 from conda-forge and Bioconda. The API also runs with `mkdssp` 4.0.4. The native application needs its mmCIF dictionary even for PDB input. The Python code uses only the standard library. No model weights are required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("dssp", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call dssp --input tools/structure_analysis/protein_structure_analysis/dssp/examples/request.json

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
This CLI runs on CPU. It requires a writable temporary directory and access to the DSSP data dictionary.

This interface accepts fixed-width PDB input only and returns classic DSSP text. Insufficient backbone coordinates can cause residues to be omitted. The raw DSSP sequential index can jump across a break. Use the original residue numbers and insertion codes when matching rows to a structure.

If the dictionary cannot be loaded, reinstall the Conda package with its dependencies and check the version reported by `./install.sh --check`. For an empty residue table, confirm the input includes protein backbone ATOM records. An empty or incomplete report raises an error even if the process exits successfully.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/PDB-REDO/dssp
```

### License

```yaml
software: BSD-2-Clause (DSSP 4.0.4 package copyright)
reference: https://github.com/PDB-REDO/dssp
weights: not applicable
data: Check RCSB PDB usage policies and the terms of the installed mmCIF dictionary.
redistribution: Retain copyright and license notices. Review the target DSSP release before redistribution.
```

### Citation

```bibtex
@article{kabsch1983dssp,
  author = {Kabsch, Wolfgang and Sander, Christian},
  title = {Dictionary of protein secondary structure: Pattern recognition of hydrogen-bonded and geometrical features},
  journal = {Biopolymers},
  year = {1983},
  volume = {22},
  pages = {2577--2637},
  doi = {10.1002/bip.360221211}
}
@misc{dssp,
  title = {DSSP},
  howpublished = {\url{https://github.com/PDB-REDO/dssp}}
}
```
