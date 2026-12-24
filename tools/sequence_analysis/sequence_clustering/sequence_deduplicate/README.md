# Exact duplicate removal

## Overview

Biological sequence collections frequently contain identical entries duplicated across database releases, differing only in letter case or surrounding whitespace. Collapsing exact duplicates prior to alignment, homology search, or model inference saves compute while keeping a traceable mapping back to original records.

This toolkit groups exact text duplicates after ASCII case and whitespace normalization, retaining the earliest row in each group as its representative.

## Background

Each supplied string is uppercased and stripped of leading/trailing whitespace to form a canonical grouping key. Records sharing the same key are merged into one group, preserving the earliest row as the representative and maintaining a source-to-representative lookup.

## Applications

Remove duplicate text entries while retaining a source-to-representative lookup.

## Installation

Run these commands from the toolkit directory on Linux x86_64. Install Conda and set HTTPS_PROXY for package downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-sequence_deduplicate"
./install.sh
./install.sh --check
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

## Model weights and dependencies

The [Conda specification](requirements.txt) uses Python 3.13 with the Python standard library. No weights or remote services are needed.

## Python API

`run(candidates: list[Record]) -> dict` returns the result directly. Use `call` with the same arguments for a structured response with `ok`, `tool` and either `result` or `error`.

## Input parameters

| Name | Type | Default | Meaning and constraints |
|---|---|---|---|
| candidates | list[Record] | required | 0–10,000 objects with exactly the two fields below |
| candidate_id | str | required | Unique case-sensitive ID, 1–256 characters |
| sequence | str | required | 1–10,000 ASCII characters with non-whitespace content |

## Output parameters

| Name | Type | Meaning |
|---|---|---|
| input_count, retained_count | int | Original and unique row counts |
| candidates | list[Record] | First IDs and normalized strings in first occurrence order |
| decisions | list[dict] | Source candidate_id, representative and retained flag in input order |

## Usage examples

Open [sequences.fasta](examples/sequences.fasta). Record IDs become `candidate_id`. The example joins wrapped lines and leaves case normalization to the operation. Use distinct FASTA IDs. The Python example passes ungapped residue strings to `run`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

rows = [
    {"candidate_id": "A", "sequence": "AC"},
    {"candidate_id": "B", "sequence": "a c"},
]
assert run(rows)["retained_count"] == 1
```

Compare the [request](examples/request.json) and [sample output](examples/response.json).

## Advanced options

Reorder the source list to choose which duplicate ID is retained. An empty input list gives an empty result.

## Hardware requirements

Local CPU only. Inputs and results reside in memory. No GPU is required.

## Limitations

Equality is exact after normalization. No similarity clustering, threshold selection, evidence merging or alphabet inference is performed.

## Troubleshooting

Make every candidate_id unique before grouping. Duplicate IDs prevent an unambiguous audit trail.

## License

The original service is a behavioral reference. Its code is absent from this package. Review the [license metadata](license.yaml) before redistribution.

## References

[Legacy handler and dependency](links.yaml) · [Software citation](cite.bib) · [Input and output schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.filters:sequence_deduplicate
legacy_operation: sequence_deduplicate
legacy_version: exact-and-mmseqs-cluster-1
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
@misc{sequence_deduplicate,
  title = {ZymeForge sequence deduplicate},
  note = {Legacy operation exact-and-mmseqs-cluster-1}
}
```
