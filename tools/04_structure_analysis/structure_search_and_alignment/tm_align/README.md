# TM-align

![TM-align Banner](assets/banner.jpg)

**TM-align** is a sequence-independent pairwise protein structure alignment algorithm for comparing two protein folds and quantifying global structural similarity with the length-normalized TM-score (0 to 1). Unlike RMSD, which scales with protein size and is easily skewed by flexible loops, the TM-score directly indicates whether two proteins share the same fold (typically $\ge 0.5$).

TM-align initializes candidate alignments from secondary-structure matching and gapless fragment threading, then alternates Kabsch rigid-body superposition with dynamic programming to maximize the TM-score. Its length-dependent distance scale $d_0(L) = 1.24\sqrt[3]{L - 15} - 1.8$ down-weights divergent termini and loops, keeping the score sensitive to the conserved structural core while normalizing to each chain length:

$$\text{TM-score} = \max \left[ \frac{1}{L_{\text{target}}} \sum_{i=1}^{L_{\text{ali}}} \frac{1}{1 + (d_i / d_0(L_{\text{target}}))^2} \right]$$

In enzyme discovery and engineering, TM-align is routinely used to evaluate predicted enzyme models against experimental crystal references, quantify global fold conservation between distant homologs, and report length-independent structural benchmarks alongside aligned RMSD and coverage.

**In ZymeKit:** This wrapper runs the local `TMalign` executable on the first protein segment of two inline PDB or mmCIF structures (`first` and `second`, with optional `-fast` mode and mean-length `-a T` normalization via `average_length`) and returns the native `report`, ordered `tm_scores`, `average_length_score`, `chain_lengths`, `aligned_length`, `rmsd_angstrom`, and `warnings`.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run tm_align --example
python zymekit.py run tm_align --file tools/structure_analysis/structure_search_and_alignment/tm_align/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/tm_align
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
One CPU process and writable temporary storage are required. Both input files are removed when the process finishes.

The interface uses `-ter 3` for the first segment of the first chain. A TER record, chain change or model boundary can end the comparison early. Inspect `chain_lengths` before interpreting the scores. Only two supplied protein coordinate records are compared.

Use alpha-carbon records in fixed-width PDB or an mmCIF `_atom_site` table. If an input has no recognized segment or the native output lacks one score, inspect `TMalign -v` and run `./install.sh --check`. The [schema](schema.json) lists the input bounds.

## Sources & Citation

**Source**:
- https://zhanggroup.org/TM-align/
- https://github.com/pylelab/USalign
- https://doi.org/10.1093/nar/gki524

**License**: BSD-like (Bioconda tmalign 20240303)

**Citation**:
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
