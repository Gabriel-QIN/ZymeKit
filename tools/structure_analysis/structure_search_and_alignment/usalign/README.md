# US-align

Perform universal structure alignment of proteins, complexes, and nucleic acids with TM-score scoring. Upstream: [US-align](https://zhanggroup.org/US-align/).

## What It Does
- Accepts two PDB/mmCIF structures (monomers or complexes).
- Returns TM-scores, RMSD, aligned length, sequence identity, and optional superposition metadata.
- Use cases: complex/multimer comparison, RNA/protein alignment, and unified structural benchmarking.

## How It Works
Extends TM-align's iterative superposition algorithm to multimeric protein complexes, RNA/DNA, and heterogeneous assemblies using a unified TM-score objective.

$$\text{TM-score} = \max \left[ \frac{1}{L_{\text{target}}} \sum_{i=1}^{L_{\text{ali}}} \frac{1}{1 + (d_i / d_0(L_{\text{target}}))^2} \right]$$

## Installation & Model Weights
For an existing Linux x86-64 installation, set `PATH` so that `USalign` resolves to the desired executable. Run `./install.sh --check` to display its version and verify model and chain selection. For a dedicated environment, set `HTTPS_PROXY` or use `CONDA_OFFLINE=true` for a cached installation.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-usalign}"
python test_api.py
```

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `USalign`. Existing prefixes are tested offline and left unchanged.

The Conda recipe requests `usalign=20241201` and Python 3.13. The 20241201 package reports executable version 20241108. The local comparison also used the 20260328 build. The API requires the Python standard library and the native executable with support for `-chain1`, `-chain2`, `-model1` and `-model2`. No weights or index are required.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("usalign", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call usalign --input tools/structure_analysis/structure_search_and_alignment/usalign/examples/request.json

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
One CPU process and writable temporary storage are needed. The worker deletes its two temporary inputs after execution.

Only monomeric comparisons are supported. The bundled examples validate protein records. Numerical tolerances and supported chain identifiers can depend on the installed build.

A nonexistent chain or model can produce an empty native result even with exit code zero. The API rejects any report missing a chain length, either normalized score or the alignment summary. Check the original identifiers and the binary version, then retry.

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://zhanggroup.org/US-align/
  - https://github.com/pylelab/USalign
  - https://doi.org/10.1038/s41592-022-01585-1
  - https://www.rcsb.org/structure/1UBI
```

### License

```yaml
software: US-align license in the Bioconda 20241201 archive
reference: https://github.com/pylelab/USalign/blob/master/LICENSE
weights: not applicable
data: RCSB PDB entry 1UBI and a converted mmCIF copy
data_terms: https://www.rcsb.org/pages/policies
redistribution: Retain the header notices, reference information and copyright notice in copies or substantial portions. Confirm terms for other releases.
```

### Citation

```bibtex
@article{zhang2022usalign,
  author = {Zhang, Chengxin and Shine, Morgan and Pyle, Anna Marie and Zhang, Yang},
  title = {{US-align}: universal structure alignments of proteins, nucleic acids, and macromolecular complexes},
  journal = {Nature Methods},
  year = {2022},
  volume = {19},
  pages = {1109--1115},
  doi = {10.1038/s41592-022-01585-1}
}
```
