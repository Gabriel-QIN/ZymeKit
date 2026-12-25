# ConSurf

![ConSurf Banner](assets/banner.jpg)

**ConSurf** is an evolutionary conservation analysis framework that identifies functionally and structurally important positions in proteins and nucleic acids from homologous sequence data. It distinguishes conserved sites under strong purifying selection from variable surface positions across a protein family.

In the full ConSurf workflow, homologs are gathered and aligned into a multiple sequence alignment, a phylogenetic tree is reconstructed, and site-specific evolutionary rates are estimated via Empirical Bayesian or maximum-likelihood inference (using Rate4Site). The resulting rates are normalized onto a 1-to-9 conservation color scale and projected onto 3D protein structures.

In enzyme discovery and engineering, ConSurf guides the identification of catalytic active sites, cofactor- and substrate-binding pockets, and protein-protein interfaces, helping engineers preserve essential residues while targeting variable positions for mutagenesis.

**In ZymeKit:** This wrapper acts as an alignment parser using ConSurf's `MSA_parser.py` module on 2 to 64 equal-width aligned protein sequences with an ungapped reference first row, returning row count, column count, invariant columns, and gapped columns. It does not perform homolog search, tree building, evolutionary rate estimation, conservation grading, or 3D structure mapping.

## Installation & Model Weights

Use Linux x86_64 with Conda, Bash, curl, tar and sha256sum. Review the source terms before installing. Run from this directory and set HTTPS_PROXY for downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-consurf"
./install.sh
export PYTHON_BIN="$TOOL_PREFIX/bin/python"
export PATH="$TOOL_PREFIX/bin:$PATH"
./install.sh --check
```

For a prepared environment, run only `./install.sh --check`. It uses `$TOOL_PREFIX/bin/python` when the prefix is set, otherwise `PYTHON_BIN` or the active `python`. The check runs the bundled tests offline. Relative paths for `TOOL_PREFIX` and `SOURCE_ARCHIVE` start in the caller's working directory. Installation adds missing source files and leaves existing files in place.

The [Conda package list](requirements.txt) specifies Python 3.10 and Biopython. The installer extracts MSA_parser.py from the pinned ConSurf 1.00 mirror to `opt/evolution/ConSurf` under the prefix. The summary requires no weights or sequence database.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run consurf --example
python zymekit.py run consurf --file tools/evolutionary_analysis/evolutionary_conservation/consurf/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/evolutionary_conservation/consurf
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | yes | `—` | Equal-width aligned proteins. Uppercase standard residues and hyphens only. The first row has no gaps. |

| Output Field | Type | Description |
|---|---|---|
| `rows` | `integer` |  |
| `columns` | `integer` |  |
| `invariant_columns` | `integer` | Columns containing one residue type and no gaps. Count only, no preferred direction. |
| `gapped_columns` | `integer` | Columns containing at least one gap. |

## Limitations & Troubleshooting

No alignment generation, rate estimation, structure mapping or conservation scoring is included. The parser counts gaps separately from residue substitutions.

Remove FASTA headers and whitespace from the input strings. Confirm that the first row has no hyphens. If MSA_parser.py cannot be loaded, use the interpreter from the configured prefix.

## Sources & Citation

**Source**:
- https://consurf.tau.ac.il/
- https://github.com/leezx/ConSurf-StandAlone
- https://doi.org/10.1093/nar/gkw408

**Citation**:
```bibtex
@article{ashkenazy2016consurf,
  title = {{ConSurf} 2016: an improved methodology to estimate and visualize evolutionary conservation in macromolecules},
  author = {Ashkenazy, Haim and Abadi, Shiran and Martz, Eric and Chay, Ofer and Mayrose, Itay and Pupko, Tal and Ben-Tal, Nir},
  journal = {Nucleic Acids Research},
  year = {2016},
  volume = {44},
  number = {W1},
  pages = {W344--W350},
  doi = {10.1093/nar/gkw408}
}
```
