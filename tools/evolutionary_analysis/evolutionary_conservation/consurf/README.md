# ConSurf alignment summary

Count invariant and gapped columns in a supplied protein alignment.

## What It Does

ConSurf estimates site-specific evolutionary conservation across a multiple sequence alignment (MSA) mapped onto a phylogenetic tree, helping researchers pinpoint functionally important catalytic, binding, and structural residues. Slow-evolving sites are typically conserved under purifying selection, while variable sites tolerate greater substitution diversity.

This toolkit currently exposes an MSA column-summary operation that counts invariant and gapped columns in a supplied aligned protein FASTA file and reports descriptive site statistics.

Check the width, residue occupancy, and gap frequency of an existing alignment, or verify column counts across different exports before running full conservation scoring.

## How It Works

The ConSurf MSA parser reads an aligned FASTA file and accumulates residue types and non-gap totals at each reference position. An ungapped first row ensures that the reference positions cover every column in the alignment.

### Empirical-Bayes evolutionary conservation

ConSurf estimates the evolutionary rate $r_j$ at each alignment site $j$ over a phylogenetic tree $T$ via the empirical-Bayes posterior expectation:

$$\hat{r}_j = \mathbb{E}[r_j \mid D_j, T] = \frac{\int_0^\infty r\, P(D_j \mid T, r)\, p(r)\, dr}{\int_0^\infty P(D_j \mid T, r)\, p(r)\, dr}$$

Normalized conservation scores are standardized across the $L$ sites as:

$$z_j = \frac{\hat{r}_j - \mu_r}{\sigma_r}$$

where negative $z_j$ indicates slower evolution (higher conservation).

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/evolutionary_conservation/consurf/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("consurf", **req)
```

```bash
python zymekit.py run consurf --input tools/evolutionary_analysis/evolutionary_conservation/consurf/examples/request.json
```

```bash
cd tools/evolutionary_analysis/evolutionary_conservation/consurf
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The default command `python example.py` reads Stockholm input.

The [Stockholm 1.0](examples/alignment.sto), [A3M](examples/alignment.a3m) and [aligned FASTA](examples/alignment.afa) examples describe the same 3 rows and 4 match columns. File order is preserved. The first row is the ungapped reference.

```bash
python example.py --format stockholm
python example.py --format a3m
python example.py --format fasta
```

The example reads one Stockholm block, skips annotations and converts dot gaps to hyphens. For A3M it drops lowercase insertions (the `gt` in row two) and dot padding, keeping match states and deletion gaps. The aligned FASTA file uses hyphen gaps. The API receives the resulting rows. Use the original file if you need insertion residues or Stockholm annotations.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

result = run(rows=["ACDE", "ACDF", "AC-E"])
assert result == {"rows": 3, "columns": 4, "invariant_columns": 2, "gapped_columns": 1}
```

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

## Sources, License, and Citation

### Sources

```yaml
official: https://consurf.tau.ac.il/
source: https://github.com/leezx/ConSurf-StandAlone/tree/56d5fb4bdb7fcee979dc75d08e74216bafc1e670
revision: 56d5fb4bdb7fcee979dc75d08e74216bafc1e670
author: ConSurf team, Tel Aviv University
source_type: third-party mirror
```

### License

```yaml
code:
  spdx: NOASSERTION
  url: https://consurf.tau.ac.il/terms/
  attribution_required: true
  commercial_use: unverified
  redistribution: not cleared
weights: none
database: No external database bundled
third_party:
  Conda: See conda-meta for package licenses
```

### Citation

```bibtex
@misc{consurf,
  author = {{ConSurf team, Tel Aviv University}},
  title = {{ConSurf software}},
  howpublished = {\url{https://consurf.tau.ac.il/}},
  note = {Software snapshot 56d5fb4bdb7fcee979dc75d08e74216bafc1e670}
}
```
