# Biopython Bio.PDB

Parse, inspect, and summarize PDB/mmCIF structures with Biopython's SMCRA hierarchy. Upstream: [Biopython Bio.PDB](https://github.com/biopython/biopython).

## What It Does
- Accepts a PDB or mmCIF coordinate block.
- Returns model, chain, residue, and atom counts and optional structural statistics.
- Use cases: automated structure QC, chain/heteroatom inventory, and preprocessing for downstream tools.

## How It Works
Loads atomic coordinates into the Structure–Model–Chain–Residue–Atom (SMCRA) hierarchy and computes structural summaries, residue counts, and pairwise Euclidean distances.

$$d_{ij} = \|\mathbf{r}_i - \mathbf{r}_j\|_2$$

## Installation & Model Weights
Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. Its `bin/python` takes precedence over `PYTHON_BIN`. Existing prefixes are tested offline and left unchanged.

On Linux x86-64, run `./install.sh --check` to test the active environment. For a dedicated Conda prefix, configure HTTPS_PROXY and run the commands below. The installer runs the real regression example. Fresh resolution depends on package availability.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-bio_pdb}"
python test_api.py
```

[requirements.txt](requirements.txt) pins Biopython 1.88. Pip resolves its NumPy dependency. Parsing requires no weights, database or network access.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("bio_pdb", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call bio_pdb --input tools/structure_analysis/protein_structure_analysis/bio_pdb/examples/request.json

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
The reference example runs on CPU. Larger inputs may require more memory.

Bio.PDB counts one selected position for a disordered atom. The mmCIF reader uses author residue numbering. Input must contain the required coordinate and identifier fields. A PDB file only supplies its own chain IDs.

For missing chain labels, verify `file_format="mmcif"` and `use_author_chains=False`. For empty selections, inspect the one-based model index and the hetero filter. Run `./install.sh --check` for the packaged examples.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://biopython.org/
```

### License

```yaml
data: unverified
installed_distributions:
  biopython:
    license: LicenseRef-Biopython-License-Agreement
    version: '1.88'
redistribution: Review upstream terms before distributing.
reference: https://biopython.org/
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{bio_pdb,
  title = {Biopython Bio.PDB},
  howpublished = {\url{https://biopython.org/}}
}
```
