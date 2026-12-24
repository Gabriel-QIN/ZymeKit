# TM-align

Align two protein structures and compute the length-independent TM-score and RMSD.

## What It Does

**TM-align** is the standard sequence-independent pairwise structure alignment tool for comparing two protein folds and quantifying global similarity with the length-normalized **TM-score** (0 to 1). Unlike RMSD, which grows with protein size and is easily skewed by a single flexible loop, the TM-score directly indicates whether two proteins share the same fold (typically ≥ 0.5), making it essential for model evaluation, fold classification, and benchmarking predicted enzyme structures against crystal references.

**Supported operations in ZymeKit:**
- Accepts two protein structures (PDB or mmCIF) and returns TM-scores normalized to both chains, RMSD, aligned residue length, and sequence identity.

**Scientific use cases:**
- Evaluating predicted protein models (e.g., AlphaFold, Boltz, ESMFold) against experimental crystal structures.
- Assessing global fold similarity and domain conservation between enzyme homologs.
- Reporting length-independent structural benchmarks alongside aligned RMSD and coverage.

## How It Works

TM-align initializes candidate alignments from secondary-structure matching and gapless fragment threading, then alternates between Kabsch rigid-body superposition and dynamic programming to iteratively maximize the TM-score. Because the distance-scaling factor $d_0(L) = 1.24\sqrt[3]{L - 15} - 1.8$ accounts for protein chain length and down-weights distant outliers, the resulting score remains sensitive to the conserved structural core even when flexible termini or loops diverge. It reports TM-scores normalized to both the query and target chain lengths for unambiguous comparison.

$$\text{TM-score} = \max \left[ \frac{1}{L_{\text{target}}} \sum_{i=1}^{L_{\text{ali}}} \frac{1}{1 + (d_i / d_0(L_{\text{target}}))^2} \right]$$

## Installation & Model Weights
On Linux x86-64 with `TMalign` on `PATH`, run `./install.sh --check` to print the version and test the actual binary. For a dedicated Conda environment, configure `HTTPS_PROXY` or use `CONDA_OFFLINE=true` with cached packages. Run from this directory.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-tm_align}"
python example.py
```

Set `TOOL_PREFIX` to use a specific environment for both installation and `--check`. Relative prefixes resolve from the calling directory. The prefix must contain Python and `TMalign`. Existing prefixes are tested offline and left unchanged.

The installer pins the Bioconda package `tmalign=20240303` and Python 3.13. The parser recognizes both the `Chain` labels of the 20220412 build and the `Structure` labels of the 20240303 build. Python requires only the standard library. No model files or search database are needed.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("tm_align", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call tm_align --input tools/structure_analysis/structure_search_and_alignment/tm_align/examples/request.json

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
One CPU process and writable temporary storage are required. Both input files are removed when the process finishes.

The interface uses `-ter 3` for the first segment of the first chain. A TER record, chain change or model boundary can end the comparison early. Inspect `chain_lengths` before interpreting the scores. Only two supplied protein coordinate records are compared.

Use alpha-carbon records in fixed-width PDB or an mmCIF `_atom_site` table. If an input has no recognized segment or the native output lacks one score, inspect `TMalign -v` and run `./install.sh --check`. The [schema](schema.json) lists the input bounds.

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://zhanggroup.org/TM-align/
  - https://github.com/pylelab/USalign
  - https://doi.org/10.1093/nar/gki524
  - https://www.rcsb.org/structure/1UBI
```

### License

```yaml
software: Bioconda tmalign 20240303 declares a BSD-like license. Check the notices for each standalone executable.
reference: https://github.com/pylelab/USalign
weights: not applicable
data: RCSB PDB entry 1UBI and its local mmCIF conversion
data_terms: https://www.rcsb.org/pages/policies
redistribution: Verify the terms of the selected release and retain all notices.
```

### Citation

```bibtex
@article{zhang2005tmalign,
  author = {Zhang, Yang and Skolnick, Jeffrey},
  title = {{TM-align}: a protein structure alignment algorithm based on the {TM-score}},
  journal = {Nucleic Acids Research},
  year = {2005},
  volume = {33},
  pages = {2302--2309},
  doi = {10.1093/nar/gki524}
}
```
