# HMMER phmmer two-record comparison

## Overview

Compare exactly two short, supplied protein strings with `phmmer`. Read one whole-record bit score or an explicit reason why the program did not print a score.

## Background

The first record goes to standard input. The second becomes the only entry in a private, temporary FASTA file. The adapter reads the complete-sequence score from HMMER's `--tblout` table after checking that the program and table finished successfully. The temporary files are removed on return or failure.

## Applications

Use an alphabet pair to explore the FASTA input convention and learn how a complete HMMER report can have no data row. A bit score is a model-dependent statistic and has no experimental units.

## Installation

To use an existing HMMER installation, put the executable directory on `PATH` and run these commands from this toolkit. The check runs offline.

```bash
export PYTHON_BIN="$(command -v python3)"
./install.sh --check
"$PYTHON_BIN" example.py
```

Run `./install.sh` to reuse an available `phmmer` executable. To select a dedicated Conda environment, configure `HTTPS_PROXY` for package downloads and run the commands below. The installer reuses a compatible prefix without changing it.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-hmmer"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

This prefix can also serve the hmmbuild alignment summary. The installer checks the native version and executes the [regression tests](test_api.py).

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python and `phmmer` from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment.

## Model weights and dependencies

Use Python 3.10 or later, Bash and a threaded HMMER 3 release with `phmmer`. The [Conda specification](requirements.txt) selects Python 3.11 and HMMER 3.4 for a new prefix. The Python code uses only the standard library. No weights or databases are required.

## Python API

`run(first: str, second: str, threads: int = 1, timeout: int = 15) -> dict` returns one pair comparison. `call` uses the same arguments and returns `ok`, `tool` and either `result` or `error`. See [api.py](api.py) and [schema.json](schema.json).

## Input parameters

| Argument | Type | Required | Default | Accepted values | Native option and effect |
|---|---|---|---|---|---|
| first | str | yes | — | 1–64 standard uppercase amino acid letters | Write one FASTA record to standard input with `--qformat fasta`. |
| second | str | yes | — | 1–64 standard uppercase amino acid letters | Write one temporary FASTA record with `--tformat fasta`. |
| threads | int | no | 1 | 1 or 2 | Pass the number of CPU workers to `--cpu`. |
| timeout | int | no | 15 | 1–60 seconds | Limit the duration of the native process. |

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| lengths | list[int] | Residue counts of the first and second record in order. |
| bit_score | float or null | HMMER complete-sequence score in bits, or null when absent. |
| missing_reason | str or null | `no_reported_comparison` if HMMER completed without a score. Null when a score is present. |
| threads | int | Worker count passed to the native command. |

## Usage examples

[sequences.fasta](examples/sequences.fasta) contains two copies of the standard protein alphabet from the BLASTp teaching example. The [example reader](example.py) joins wrapped lines, converts letters to uppercase and uses record order to set `first` and `second`. Original titles stay in the FASTA file. Check the [request](examples/request.json) and [recorded response](examples/response.json).

```bash
python example.py
python api.py < examples/request.json
```

```python
from api import run
from example import request

result = run(**request)
assert "hits" in result
```

## Advanced options

Use `run(**request, threads=2, timeout=30)` to change the native worker count and subprocess limit. The teaching example keeps HMMER's scoring and reporting defaults fixed. The test compares bit scores within 0.05 bits, half of the printed 0.1-bit step.

## Hardware requirements

Tested on Linux x86-64 CPU with HMMER 3.3.2 and Python 3.13.12, and with HMMER 3.4 and Python 3.11.17. The process needs a writable system temporary directory. Peak memory is unknown.

## Limitations

The old `cli-wrapper-1.0` registration supported broader searches. This operation has no database argument, batch input, result ranking or reporting controls. Scores may depend on record order. An absent score has no interpretation as a measured zero or a biological conclusion.

## Troubleshooting

Check that each argument contains one sequence with the FASTA header removed. A short pair can finish successfully with `missing_reason="no_reported_comparison"`. An incomplete native table or a nonzero process exit produces an error. Confirm that `phmmer -h` reports HMMER 3 and check temporary directory permissions.

## License

Both tested HMMER binaries report BSD licensing. Keep the copyright, conditions and disclaimer when redistributing them. No native executable or legacy handler code is bundled. See [license metadata](license.yaml).

## References

[HMMER source](https://github.com/EddyRivasLab/hmmer) · [phmmer manual](https://manpages.debian.org/bookworm/hmmer/phmmer.1.en.html) · [Legacy registration and sources](links.yaml) · [Citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: phmmer
legacy_version: cli-wrapper-1.0
legacy_handler: zymeforge.harness.tools:phmmer_search
legacy_scope: Registration reference only. A single supplied pair is compared.
source: https://github.com/EddyRivasLab/hmmer
native_program: https://github.com/EddyRivasLab/hmmer/blob/hmmer-3.3.2/src/phmmer.c
manual: https://manpages.debian.org/bookworm/hmmer/phmmer.1.en.html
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
example: Two synthetic alphabet records reused from the BLASTp teaching example
```

### Citation

```bibtex
@article{eddy2011phmmer,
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
