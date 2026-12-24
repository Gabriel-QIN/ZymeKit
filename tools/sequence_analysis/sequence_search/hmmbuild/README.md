# HMMER hmmbuild alignment summary

## Overview

Check one small, existing protein alignment with the real `hmmbuild` program. The result gives the number of rows, alignment width, gap count and number of consensus columns.

## Background

The adapter writes ordered rows to standard input in Stockholm or aligned FASTA format. It reads `nseq`, `alen` and `mlen` from the single native summary row and counts hyphens in the supplied rows. A column containing only gaps contributes to the alignment width and can be absent from the consensus. The program sends its native model output to the operating system's null device.

## Applications

Compare different file encodings of the same classroom alignment. Check whether an unexpected width comes from insertion characters, deleted residues or a malformed block.

## Installation

Run these commands from the toolkit directory to check an existing HMMER installation offline. Set `PATH` to include the desired HMMER binary directory.

```bash
export PYTHON_BIN="$(command -v python3)"
./install.sh --check
"$PYTHON_BIN" example.py
```

Run `./install.sh` to reuse `hmmbuild` on `PATH` when available. For a separate Conda environment, configure `HTTPS_PROXY` for downloads and run the following commands. A compatible existing prefix is reused without modification.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-hmmer"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The installer checks the HMMER version and runs the [regression tests](test_api.py). Both HMMER teaching tools can share the same prefix.

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python and `hmmbuild` from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment.

## Model weights and dependencies

Python 3.10 or later, Bash and a threaded HMMER 3 installation with `hmmbuild` are sufficient. The [Conda specification](requirements.txt) selects Python 3.11 and HMMER 3.4 for a new environment. The adapter uses the Python standard library. No checkpoints, databases or persistent model files are required.

## Python API

`run(rows: list[str], native_format: str = "stockholm", threads: int = 1, timeout: int = 15) -> dict` returns a summary. `call` accepts the same arguments and returns `ok`, `tool` and either `result` or `error`. See the [implementation](api.py) and [JSON Schema](schema.json).

## Input parameters

| Argument | Type | Required | Default | Accepted values | Native option and effect |
|---|---|---|---|---|---|
| rows | list[str] | yes | — | 2–8 equal-width rows of 1–64 columns | One protein alignment on standard input with `--amino`. Each row contains standard uppercase amino acid letters, optional hyphen gaps and at least one residue. |
| native_format | str | no | stockholm | stockholm, fasta | Serialize the rows and set `--informat stockholm` or `--informat afa`. |
| threads | int | no | 1 | 1 or 2 | Set HMMER worker count with `--cpu`. |
| timeout | int | no | 15 | 1–60 seconds | Stop the native subprocess after this limit. |

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| row_count | int | Number of input records reported by HMMER. |
| columns | int | Width of the supplied alignment including gaps. |
| gap_cells | int | Total count of hyphens across all rows. |
| consensus_columns | int | Number of consensus columns reported as `mlen`. This can be smaller than `columns`. |
| native_format | str | Format used to pass the rows to HMMER. |
| threads | int | Worker count supplied to HMMER. |

## Usage examples

The three files contain the same synthetic teaching alignment from the Logomaker example. [Stockholm](examples/alignment.sto) is the default. [Aligned FASTA](examples/alignment.afa) keeps every column. [A3M](examples/alignment.a3m) represents insertions in lowercase. The [example reader](example.py) drops A3M lowercase letters and dot padding, including the second record's `gt`. It ignores Stockholm annotations and maps Stockholm dot gaps to hyphens. Record order is retained. Titles and IDs are omitted from the numeric summary.

```bash
python example.py --format stockholm
python example.py --format fasta
python example.py --format a3m
python api.py < examples/request.json
```

The [request](examples/request.json) contains the normalized rows. Compare the [recorded result](examples/response.json) to the output of this example.

```python
from api import run
from example import request

result = run(**request)
assert result["nseq"] >= 1
assert "hmm_profile" in result
```

## Advanced options

The example's `--format` selects the file reader. The API's `native_format` selects the encoding sent to HMMER after reading the file. Repeat the check with `run(**request, native_format="fasta", threads=2)` to exercise HMMER's aligned FASTA reader.

## Hardware requirements

Verified on Linux x86-64 CPU with HMMER 3.3.2 and Python 3.13.12, and with HMMER 3.4 and Python 3.11.17. The API streams the supplied rows without a writable output directory. Peak memory is unknown.

## Limitations

Only one teaching alignment is accepted. The bundled readers expect one row per Stockholm ID and one FASTA entry per record. The legacy `typed-hmmer-1` registration also produced a reusable profile artifact. This operation returns counts only. It does not retain models or perform a search.

## Troubleshooting

If row widths differ, check for retained A3M insertions or missing deletion gaps. If HMMER cannot identify consensus columns, inspect the existing alignment for empty or predominantly gapped columns. A failed native process or timeout produces an error.

## License

HMMER 3.3.2 and 3.4 report a BSD license. Retain the applicable copyright, conditions and disclaimer if redistributing the software. This toolkit contains synthetic examples and a separate adapter. No native binary or legacy handler code is bundled. See [license metadata](license.yaml).

## References

[HMMER source](https://github.com/EddyRivasLab/hmmer) · [hmmbuild manual](https://manpages.debian.org/bookworm/hmmer/hmmbuild.1.en.html) · [Legacy registration and sources](links.yaml) · [Citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: hmmbuild
legacy_version: typed-hmmer-1
legacy_handler: zymeforge.harness.profile_tools:hmmbuild_profile
legacy_scope: Registration reference only. No output profile is retained.
source: https://github.com/EddyRivasLab/hmmer
native_program: https://github.com/EddyRivasLab/hmmer/blob/hmmer-3.3.2/src/hmmbuild.c
manual: https://manpages.debian.org/bookworm/hmmer/hmmbuild.1.en.html
conda: https://anaconda.org/bioconda/hmmer
```

### License

```yaml
adapter: No separate license declared
legacy_code: Not bundled
software: HMMER 3.3.2 and 3.4
license: BSD
source: https://github.com/EddyRivasLab/hmmer
redistribution: Preserve the applicable copyright, conditions and disclaimer.
weights: none
database: none
example: Synthetic alignment reused from the Logomaker teaching example
```

### Citation

```bibtex
@article{eddy2011hmmbuild,
  author = {Eddy, Sean R.},
  title = {Accelerated Profile {HMM} Searches},
  journal = {PLoS Computational Biology},
  volume = {7},
  number = {10},
  pages = {e1002195},
  year = {2011},
  doi = {10.1371/journal.pcbi.1002195}
}
```
