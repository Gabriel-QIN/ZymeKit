# FASTA summary

## Overview

FASTA is the standard plain-text interchange format for protein and nucleotide sequences across bioinformatics pipelines. Before aligning, clustering, or submitting sequences to downstream models, researchers routinely check record counts, sequence-length distributions, and formatting consistency.

This toolkit parses a supplied unaligned ASCII FASTA document entirely in memory and returns compact summary statistics without writing files or launching external programs.

## Background

The adapter validates record boundaries and header formatting using standard Python parsing, accumulating total record counts, residue lengths, and sequence summary statistics directly from the in-memory text buffer.

## Applications

Check counts, lengths and document integrity without including sequences in the result.

## Installation

Run these commands from the toolkit directory on Linux x86_64. Install Conda and set HTTPS_PROXY for package downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-fasta_summary"
./install.sh
./install.sh --check
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

## Model weights and dependencies

The [Conda specification](requirements.txt) uses Python 3.13 with the Python standard library. No weights or remote services are needed.

## Python API

`run(fasta: str, expected_sha256: str | None = None) -> dict` returns the result directly. Use `call` with the same arguments for a structured response with `ok`, `tool` and either `result` or `error`.

## Input parameters

| Name | Type | Default | Meaning and constraints |
|---|---|---|---|
| fasta | str | required | 1–1,000,000 ASCII characters. Use unique headers and unaligned letters A–Z except J and O. |
| expected_sha256 | str | omitted | Optional lowercase 64-character hexadecimal digest to compare with the original input. |

## Output parameters

| Name | Type | Meaning |
|---|---|---|
| record_count | int | Number of records |
| total_residues | int | Sum of record lengths |
| min_length, max_length | int | Extremes in residues |
| records | list[dict] | Each record's id and length, in source order |
| input_sha256 | str | SHA-256 of the original text |
| schema_version, format, alphabet_policy | str | Report version, file format and alphabet convention |

## Usage examples

Open [sequences.fasta](examples/sequences.fasta). Keep FASTA titles, wrapped lines and the final newline for the checksum. The example passes the file contents as `fasta`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

result = run(">one\nAC\nDE\n>two\nGHT\n")
assert result["record_count"] == 2 and result["total_residues"] == 7
```

Compare the [request](examples/request.json) and [sample output](examples/response.json).

## Advanced options

Pass expected_sha256 to reject changed data. Read bytes and decode as ASCII to preserve CRLF line endings when verifying a file.

## Hardware requirements

Local CPU only. Inputs and results reside in memory. No GPU is required.

## Limitations

This API accepts inline text. It does not handle compressed attachments, notebook artifact IDs or server-side file admission.

## Troubleshooting

Check for repeated first tokens, empty records, spaces within sequence lines and alignment gaps.

## License

The original service is a behavioral reference. Its code is absent from this package. Review the [license metadata](license.yaml) before redistribution.

## References

[Legacy handler and dependency](links.yaml) · [Software citation](cite.bib) · [Input and output schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.fasta_summary:summarize_fasta
legacy_operation: fasta_summary
legacy_version: 1.0.0
library: https://docs.python.org/3/library/
```

### License

```yaml
adapter: unverified
legacy_code: not bundled
weights: none
dependency: https://docs.python.org/3/license.html
```

### Citation

```bibtex
@misc{fasta_summary,
  title = {ZymeForge fasta summary},
  note = {Legacy operation 1.0.0}
}
```
