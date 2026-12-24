# DALI masked MSA file quality

## Overview

Count rows, columns, gap cells and insertion symbols in an existing teaching alignment. The result contains only file-level totals and one gap fraction. This reader does not run DALI, construct an alignment, change columns or return sequences.

## Background

The former `dali_masked_msa` registration used the label `dali-reference-masked-1`. Its archived examples use aligned FASTA with one header per row. The legacy description says target insertions were omitted. An aligned FASTA alone cannot recover those insertions.

The alternative teaching files demonstrate how notation differs across formats. A3M can encode inserted residues as lowercase letters, while lowercase letters in the supported aligned FASTA and Stockholm files occupy ordinary columns.

## Applications

Check the dimensions of a teaching alignment across file encodings. Distinguish an all-gap column from a column with gaps in some rows. Use the insertion counts to describe the supplied A3M text.

## Installation

The reader runs with Python 3.10 or later and uses only the standard library. To verify an existing interpreter, run the following commands in this directory.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

With no explicit prefix, `./install.sh` reuses a compatible interpreter. For a dedicated environment, set `HTTPS_PROXY` before package downloads or set `CONDA_OFFLINE=true` when the Conda cache is populated.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-dali_masked_msa"
./install.sh
"$TOOL_PREFIX/bin/python" example.py
```

An explicit `TOOL_PREFIX` takes precedence over `PYTHON_BIN`. The local `--check` command never downloads dependencies.

## Model weights and dependencies

The [Conda specification](requirements.txt) selects Python 3.13 and pip. The file reader uses no model weights, DaliLite executable, coordinate files or search database. It reads only the supplied alignment text.

## Python API

`run(alignment: str, alignment_format: str = "fasta") -> dict` returns aggregate counts. `call` accepts the same arguments and wraps the output with `ok`, `tool` and either `result` or `error`. See [api.py](api.py) and [schema.json](schema.json).

## Input parameters

| Name | Type | Required | Default | Accepted values and effect |
|---|---|---|---|---|
| `alignment` | str | yes | — | One inline ASCII alignment, 1 to 1,000,000 characters. At least two distinct row IDs with matching nonzero column counts. |
| `alignment_format` | str | no | `fasta` | Interpret the text as aligned `fasta`, `a3m` or a single `stockholm` block. |

Aligned FASTA and A3M accept wrapped rows. The first word after each `>` is the identifier. Hyphens consume one column and count as a gap. Aligned FASTA letters of either case consume one column. Dots are invalid there.

In A3M, lowercase letters are insertions and dots are insertion padding. Neither consumes a match column. In Stockholm, a dot counts as a gap within a column. Use one non-interleaved Stockholm 1.0 block with one row per ID and a closing `//`. The optional RF line must contain one `x` or `X` per column.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation`, `alignment_generated` | str, bool | Always `alignment_quality` and `false`. |
| `format` | str | The selected input notation. |
| `rows`, `columns` | int | Number of records and shared column count. A3M counts only match columns. |
| `gap_cells` | int | Total gap symbols occupying columns. |
| `gap_fraction` | float | Gap cells divided by rows times columns. The value is between 0 and 1. |
| `columns_with_gaps` | int | Columns containing one or more gaps, including all-gap columns. |
| `all_gap_columns` | int | Columns with a gap in every row. |
| `insertion_residues`, `insertion_padding` | int or null | A3M lowercase residue and dot counts. Both are null for the other formats. |
| `insertion_reason` | str or null | Explanation when A3M insertion counts are unavailable. |

## Usage examples

The three files are the project's short illustrative alignment from the pyMSAviz examples. They contain four rows and twelve columns with three gaps. The A3M file also contains two lowercase insertion characters. They are teaching data with no claim of DALI provenance.

- [Aligned FASTA](examples/teaching.afa) is the default and supplies the full text in [request.json](examples/request.json).
- [A3M](examples/teaching.a3m) includes the two lowercase characters in the second row.
- [Stockholm](examples/teaching.sto) includes an RF annotation spanning all twelve columns.

The [example script](example.py) resolves the selected file relative to its own directory and passes its original text to `run`.

```bash
python example.py --format fasta
python example.py --format a3m
python example.py --format stockholm
python api.py < examples/request.json
python test_api.py
```

```python
from api import run
from example import request

result = run(**request)
assert "masked_alignment" in result
```

## Advanced options

Always specify the source notation when it differs from the default. The [tests](test_api.py) cover wrapped rows, dot padding, all-gap columns, mismatched widths and mixed Stockholm blocks. There are no filtering or sorting controls.

## Hardware requirements

CPU only. The reader holds the supplied text in memory and counts gaps by their column positions. It makes no external service calls.

## Limitations

The reader measures notation and dimensions only. It cannot establish coordinate correspondence, recover omitted insertions or judge biological alignment quality. Interleaved Stockholm files and RF annotations that distinguish insert columns are unsupported. No identifiers, per-row statistics, masks or column indices are returned.

## Troubleshooting

If rows appear to have different widths, check whether the file uses lowercase A3M insertions. Raw text lengths can differ even when match widths agree. An absent insertion count for aligned FASTA or Stockholm means the A3M notation is unavailable.

## License

This independent reader includes no DaliLite software or legacy alignment implementation. DaliLite has its own academic and noncommercial terms. The supplied examples come from the project's teaching materials. See the [license record](license.yaml).

## References

- [Legacy registration source reference](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_alignment/dali_masked) and [Holm, Protein Science, 2020](https://doi.org/10.1002/pro.3749) give historical context.
- [Stockholm format](https://sonnhammer.sbc.su.se/Stockholm.html) · [HH-suite A3M documentation](https://github.com/soedinglab/hh-suite/wiki)
- [Citations](cite.bib) · [Source notes](links.yaml)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: dali_masked_msa
legacy_version: dali-reference-masked-1
legacy_entry_type: registry
legacy_handler: zymeforge.harness.profile_tools:dali_masked_align
scope: Existing teaching alignment text only. No alignment generation or DALI execution.
legacy_evidence:
- ZymeForge dali_masked README describes omitted target insertions.
- ZymeForge test_dali_masked_msa.py checks aligned FASTA output.
fixtures: Project pyMSAviz illustrative aligned FASTA, A3M and Stockholm files, renamed without changing the bytes.
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_alignment/dali_masked
- https://doi.org/10.1002/pro.3749
- https://sonnhammer.sbc.su.se/Stockholm.html
- https://github.com/soedinglab/hh-suite/wiki
```

### License

```yaml
implementation: Independent Python text reader. No DALI code or legacy alignment implementation bundled.
dependency: https://docs.python.org/3/license.html
legacy_reference: The legacy source manifest separates repository code, a contributed algorithm and external DALI terms.
dalilite_reference:
  terms: The referenced DaliLite v5 release limits use to academic and noncommercial purposes. Commercial use requires prior written permission.
  source: https://github.com/liisaholm/DaliLite.v5/blob/152dc04c257019d1714bf198592a69853c3f4681/LICENCE
weights: none
data: Project teaching examples only. No third-party structural database included.
```

### Citation

```bibtex
@article{holm2020dali,
  author = {Holm, Liisa},
  title = {{DALI} and the persistence of protein shape},
  journal = {Protein Science},
  year = {2020},
  doi = {10.1002/pro.3749}
}

@misc{dali_masked_msa_quality,
  title = {{enzyme-tools} teaching alignment quality reader},
  note = {Independent file statistics on previously aligned FASTA, A3M and Stockholm records}
}
```
