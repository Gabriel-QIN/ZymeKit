# FASTA to plain JSON records

## Overview

Many automated enzyme workflows and web APIs exchange sequence records as structured JSON objects rather than multi-line FASTA text. Converting headers, optional descriptions, and wrapped sequence strings cleanly avoids ad-hoc regex parsing bugs downstream.

This toolkit parses ordinary FASTA text into JSON-compatible records in memory without generating background jobs or modifying input files.

## Background

The Biopython `SimpleFastaParser` iterator reads each FASTA header and its wrapped sequence lines. The adapter splits each title into a primary identifier and an optional description string while preserving original letter casing.

## Applications

Inspect FASTA metadata with general JSON tooling or exchange records between parsers.

## Installation

Run these commands from the toolkit directory on Linux x86_64. Install Conda and set HTTPS_PROXY for package downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-fastatojson"
./install.sh
./install.sh --check
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

If the Conda cache lacks the Biopython archive, use a dedicated prefix and a trusted local directory containing Biopython 1.88 and compatible NumPy wheels for Python 3.13. Conda must have Python 3.13, pip and their dependencies cached. The optional command uses offline Conda and installs wheels with the package index disabled. It can also install the pinned release into an existing prefix.

```bash
./install.sh --offline-wheels /path/to/wheels
./install.sh --check
```

## Model weights and dependencies

The [Conda specification](requirements.txt) uses Python 3.13 with Biopython 1.88. No weights or remote services are needed.

## Python API

`run(fasta: str, include_description: bool = True) -> dict` returns the result directly. Use `call` with the same arguments for a structured response with `ok`, `tool` and either `result` or `error`.

## Input parameters

| Name | Type | Default | Meaning and constraints |
|---|---|---|---|
| fasta | str | required | 1–1,000,000 ASCII characters starting with a FASTA header. Each record requires sequence letters. |
| include_description | bool | True | Include the remainder of the title after the ID in every output record |

## Output parameters

| Name | Type | Meaning |
|---|---|---|
| record_count | int | Number of parsed records |
| records | list[dict] | Ordered id and sequence fields with optional description |

## Usage examples

Open [sequences.fasta](examples/sequences.fasta). FASTA titles, mixed case and wrapped lines go to the parser as one text string. The example passes the file contents as `fasta`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

result = run(">a sample\nAc\nDe\n", include_description=False)
assert result["record_count"] == 1
assert result["records"][0]["id"] == "a"
assert result["records"][0]["sequence"] == "AcDe"
assert "description" not in result["records"][0]
```

Compare the [request](examples/request.json) and [sample output](examples/response.json).

## Advanced options

Set include_description to False to omit the description key entirely. Repeated IDs remain distinct records.

## Hardware requirements

Local CPU only. Inputs and results reside in memory. No GPU is required.

## Limitations

This is a partial migration of the format conversion step. The result is a plain record table. Model-specific input files and prediction jobs are outside this operation.

## Troubleshooting

Start with a header in column one and remove gaps, punctuation and empty records.

## License

The original service is a behavioral reference. Its code is absent from this package. Review the [license metadata](license.yaml) before redistribution.

## References

[Legacy handler and dependency](links.yaml) · [Software citation](cite.bib) · [Input and output schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.preparation_tools:convert_fasta
legacy_operation: fastatojson
legacy_version: '1'
library: https://biopython.org/
```

### License

```yaml
adapter: unverified
legacy_code: not bundled
weights: none
dependency: https://github.com/biopython/biopython/blob/master/LICENSE.rst
```

### Citation

```bibtex
@misc{fastatojson,
  title = {ZymeForge fastatojson},
  note = {Legacy operation 1}
}
@article{biopython, title={Biopython}, doi={10.1093/bioinformatics/btp163}, year={2009}}
```
