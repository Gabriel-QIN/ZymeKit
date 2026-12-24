# DaliLite

Compare protein 3D structures via distance-matrix alignment using DaliLite v5.

## What It Does

**DaliLite** (v5) is a classic, gold-standard method for pairwise protein 3D structure comparison that excels at detecting remote fold homology even when sequence identity has faded into the twilight zone. Unlike rigid superposition tools that penalize hinge motions or domain rearrangements, DaliLite's internal distance-matrix comparison remains robust to conformational flexibility and provides an interpretable statistical Z-score for assessing structural similarity across enzyme superfamilies.

**Supported operations in ZymeKit:**
- Accepts two PDB structures (query and target) and returns the Dali Z-score, RMSD, sequence identity, and aligned residue counts.

**Scientific use cases:**
- Detecting distant evolutionary relationships and shared catalytic folds among low-identity enzymes.
- Clustering homologous domains and assessing structural similarity despite flexible domain hinges.
- Benchmarking predicted structural models against experimental reference folds.

## How It Works

DaliLite encodes each protein chain as a 2D matrix of all intramolecular $\text{C}\alpha$–$\text{C}\alpha$ pairwise distances, producing a coordinate-frame-invariant geometric fingerprint that does not require an initial 3D superposition. It searches for structurally equivalent submatrices between the query and target by maximizing the weighted elastic similarity score $S(A, B)$, rewarding conserved local and long-range distances while tolerating slight domain shifts. Finally, raw scores are normalized by chain length to report the Dali Z-score alongside aligned length, RMSD, and sequence identity.

$$S(A, B) = \sum_{i,j \in \text{aligned}} \left(\theta - \frac{|d_{ij}^A - d_{ij}^B|}{\bar{d}_{ij}}\right) w(\bar{d}_{ij})$$

## Installation & Model Weights
Run `./install.sh` with Git, GCC, GNU Fortran, Make and Perl available. It reuses dali.pl on PATH or fetches and builds DaliLite v5 commit `152dc04c257019d1714bf198592a69853c3f4681` in `$HOME/.local/opt/DaliLite.v5` via the configured HTTPS proxy. A specified `DALI_ROOT` takes precedence over PATH in both modes. Relative paths resolve from the calling directory. Add its bin directory to PATH before running Python. Select the interpreter separately with `PYTHON_BIN`. Use a path without spaces or shell metacharacters because the original Perl driver invokes shell commands. Run `./install.sh --check` to check the version and run the regression test offline.

Python 3.10+ and `dali.pl, Perl and companion binaries` on Linux x86-64. Tested with DaliLite v5. No separate model weights are required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("dali", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call dali --input tools/structure_analysis/structure_search_and_alignment/dali/examples/request.json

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
CPU only. The temporary directory must allow writing files.

Only a single alphanumeric chain per input is supported. A missing summary raises an error.

Make sure the full DaliLite bin directory and Perl are on PATH. Verify the build includes serialcompare, fssp and dsspcmbi.

## Sources, License, and Citation

### Sources

```yaml
publication: https://doi.org/10.1093/bioinformatics/btz536
```

### License

```yaml
software: Academic and non-commercial use only for the pinned DaliLite v5 source
source: https://github.com/liisaholm/DaliLite.v5/blob/152dc04c257019d1714bf198592a69853c3f4681/LICENCE
commercial_use: Requires prior written permission from the copyright holder
redistribution: Non-commercial only. Preserve copyright notice and license conditions.
citation: Publications must cite Holm (2019), DOI 10.1093/bioinformatics/btz536.
legacy_distribution: The local legacy build includes a separate GPL-3.0-or-later COPYING file. Do not transfer that grant to the pinned version.
weights: none
example: PDB 1UBI (RCSB PDB, CC0)
```

### Citation

```bibtex
@article{dali,
  title={Benchmarking fold detection by DaliLite v.5},
  doi={10.1093/bioinformatics/btz536}
}
```
