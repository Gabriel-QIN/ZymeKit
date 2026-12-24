# DaliLite

Compare protein 3D structures via distance-matrix alignment using DaliLite v5. Upstream: [DaliLite](http://ekhidna2.biocenter.helsinki.fi/dali/).

## What It Does
- Accepts two PDB structures (query and target).
- Returns Dali Z-score, RMSD, sequence identity, and aligned residue counts.
- Use cases: remote fold-homology detection, structural clustering, and domain comparison.

## How It Works
Represents each structure as a C$\alpha$–C$\alpha$ intramolecular distance matrix and maximizes the similarity score $S(A,B)$ between aligned submatrices to detect remote fold homology.

$$S(A, B) = \sum_{i,j \in \text{aligned}} \left(\theta - \frac{|d_{ij}^A - d_{ij}^B|}{\bar{d}_{ij}}\right) w(\bar{d}_{ij})$$

## Installation & Model Weights
Run `./install.sh` with Git, GCC, GNU Fortran, Make and Perl available. It reuses dali.pl on PATH or fetches and builds DaliLite v5 commit `152dc04c257019d1714bf198592a69853c3f4681` in `$HOME/.local/opt/DaliLite.v5` via the configured HTTPS proxy. A specified `DALI_ROOT` takes precedence over PATH in both modes. Relative paths resolve from the calling directory. Add its bin directory to PATH before running Python. Select the interpreter separately with `PYTHON_BIN`. Use a path without spaces or shell metacharacters because the upstream Perl driver invokes shell commands. Run `./install.sh --check` to check the version and run the regression test offline.

Python 3.10+ and `dali.pl, Perl and companion binaries` on Linux x86-64. Tested with DaliLite v5. No separate model weights are required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("dali", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call dali --input tools/structure_analysis/structure_search_and_alignment/dali/examples/request.json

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
upstream: https://github.com/liisaholm/DaliLite.v5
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
