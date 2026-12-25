# DALI

![DALI Banner](assets/banner.jpg)

**DALI** is a classic pairwise protein 3D structure comparison method (implemented in DaliLite v5) that excels at detecting remote fold homology even when sequence identity has faded into the twilight zone. Unlike rigid superposition tools that penalize hinge motions or domain rearrangements, its internal distance-matrix comparison remains robust to conformational flexibility and reports an interpretable statistical Z-score.

DaliLite encodes each protein chain as a 2D matrix of intramolecular $\mathrm{C}\alpha$–$\mathrm{C}\alpha$ pairwise distances, producing a coordinate-frame-invariant geometric fingerprint that requires no initial 3D superposition. It searches for structurally equivalent submatrices between the query and target by maximizing a weighted elastic similarity score $S(A, B)$ and normalizes raw scores by chain length to compute the Dali Z-score alongside aligned length, RMSD, and sequence identity:

$$S(A, B) = \sum_{i,j \in \text{aligned}} \left(\theta - \frac{|d_{ij}^A - d_{ij}^B|}{\bar{d}_{ij}}\right) w(\bar{d}_{ij})$$

In enzyme discovery and engineering, DALI is used to detect distant evolutionary relationships and shared catalytic folds among low-identity enzymes, cluster homologous domains across flexible hinge conformations, and benchmark predicted enzyme models against experimental reference folds.

**In ZymeKit:** This wrapper runs local DaliLite v5 (`dali.pl`) on one named single protein chain from each of two inline PDB inputs (`first` and `second`, with optional asymmetric `--oneway` comparison) and returns `target_chain`, `z_score`, `rmsd_angstrom`, `aligned_length`, `target_length`, and `identity_percent`.

## Installation & Model Weights
Run `./install.sh` with Git, GCC, GNU Fortran, Make and Perl available. It reuses dali.pl on PATH or fetches and builds DaliLite v5 commit `152dc04c257019d1714bf198592a69853c3f4681` in `$HOME/.local/opt/DaliLite.v5` via the configured HTTPS proxy. A specified `DALI_ROOT` takes precedence over PATH in both modes. Relative paths resolve from the calling directory. Add its bin directory to PATH before running Python. Select the interpreter separately with `PYTHON_BIN`. Use a path without spaces or shell metacharacters because the original Perl driver invokes shell commands. Run `./install.sh --check` to check the version and run the regression test offline.

Python 3.10+ and `dali.pl, Perl and companion binaries` on Linux x86-64. Tested with DaliLite v5. No separate model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run dali --example
python zymekit.py run dali --file tools/structure_analysis/structure_search_and_alignment/dali/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/dali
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
CPU only. The temporary directory must allow writing files.

Only a single alphanumeric chain per input is supported. A missing summary raises an error.

Make sure the full DaliLite bin directory and Perl are on PATH. Verify the build includes serialcompare, fssp and dsspcmbi.

## Sources & Citation

**Source**:
- https://doi.org/10.1093/bioinformatics/btz536

**License**: Academic and non-commercial use only (DaliLite v5)

**Citation**:
```bibtex
@article{holm2019dalilite,
  author = {Holm, Liisa},
  title = {Benchmarking fold detection by {DaliLite} v.5},
  journal = {Bioinformatics},
  year = {2019},
  doi = {10.1093/bioinformatics/btz536}
}
```
