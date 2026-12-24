# Reaction label catalog

## Overview

Read a small UTF-8 table of supplied reaction records and group their IDs by text label. The result preserves the order of first appearance of each label and the input order of IDs within the group.

## Background

The grouping key is either the exact label or its Unicode case-folded text. A merged group displays the first spelling. The reaction field is checked for the expected line format. No chemical name or label is inferred from the field. The document digest covers the original UTF-8 text, including its line endings.

## Applications

Count the labels already present in a local reaction file. Compare exact and case-insensitive groupings before editing spelling inconsistencies.

## Installation

From this directory, check any compatible Python environment offline. Set `PYTHON_BIN` to select a specific interpreter.

```bash
export PYTHON_BIN="$(command -v python3)"
./install.sh --check
"$PYTHON_BIN" example.py
```

Running `./install.sh` reuses the selected interpreter by default. For a separate Conda prefix, configure `HTTPS_PROXY` before downloading packages. A compatible prefix is reused without modification.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-reaction-text"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment.

## Model weights and dependencies

Python 3.10 or later with the standard library. The [Conda specification](requirements.txt) selects Python 3.13. All three local reaction text tools can share the same environment. No weights, database, remote service or chemistry libraries are required.

## Python API

`run(tsv: str, case_sensitive: bool = True) -> dict` returns the catalog. `call` uses the same parameters and returns `ok`, `tool` and either `result` or `error`. See the [Python implementation](api.py) and [schema](schema.json).

## Input parameters

| Parameter | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| tsv | str | yes | — | 1–65,536 characters of inline TSV text. The parser accepts 1–128 data lines after the header. |
| case_sensitive | bool | no | true | When false, use `str.casefold()` for label grouping only. IDs keep their spelling. |

The unquoted header must contain `record_id`, `label` and `reaction` in order with literal tabs. Use a distinct ID with 1–64 ASCII letters, digits, periods, hyphens or underscores. Labels must contain 1–100 printable characters without outer whitespace. Each reaction contains up to 240 printable ASCII characters in `reactants>>products` form without spaces. Each dot-separated component must contain a letter. Lines end in LF or CRLF.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| record_count | int | Input data lines excluding the header. |
| label_count | int | Distinct grouping keys. |
| labels | list[dict] | Each group contains the first label spelling in `label` and the ordered `record_ids`. |
| case_sensitive | bool | Applied comparison mode. |
| input_sha256 | str | Lowercase SHA-256 digest of the UTF-8 text before splitting lines. |

## Usage examples

The [synthetic table](examples/labels.tsv) contains four ethanol-related records with intentionally varied labels. These strings omit reagents and byproducts. [example.py](example.py) decodes the file directly from bytes to preserve line endings. Compare the [default request](examples/request.json) and [recorded result](examples/response.json).

```bash
python example.py
python api.py < examples/request.json
```

```python
from api import run
from example import request

catalog = run(**request)
assert catalog["record_count"] == 4 and catalog["label_count"] == 3
assert catalog["labels"][0]["record_ids"] == ["r01", "r03"]
```

## Advanced options

Use `run(**request, case_sensitive=False)` to combine `Ethanol` and `ethanol`. The first output group then includes `r04`. The input digest stays the same across grouping modes.

## Hardware requirements

Tested on Linux x86-64 with Python 3.13.12 and CUDA hidden. The table stays in memory. Peak memory is unknown.

## Limitations

The API accepts one inline label table. The legacy catalog registration also supported database retrieval. This local operation has no external lookups, ranking or prediction. Line checks do not validate chemical structures or balance.

## Troubleshooting

If the header fails, check for a UTF-8 byte order mark or spaces in place of tabs. Duplicate IDs and blank lines produce errors. If digests differ between systems, inspect line endings before changing the data.

## License

The adapter contains a synthetic example and no bundled legacy dispatcher. Check [license metadata](license.yaml) and the [Python license](https://docs.python.org/3/license.html) before redistribution.

## References

[Legacy registration and Python references](links.yaml) · [Software citation](cite.bib) · [Regression tests](test_api.py)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.tools:reaction_catalog
legacy_operation: reaction_catalog
legacy_version: 1.0.0
legacy_reference: https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/database_retrieval/reaction_catalog
legacy_dispatcher_sha256: e8389f93e0fe9b202e439dbab486b44e23ff308ea14f38a43dbcbc93f190d9d0
unicode_casefold: https://docs.python.org/3/library/stdtypes.html#str.casefold
checksum: https://docs.python.org/3/library/hashlib.html
```

### License

```yaml
adapter: No separate license declared
example: Synthetic TSV label table using simple ethanol-related reaction strings
legacy_code: Not bundled
dependencies:
  python: https://docs.python.org/3/license.html
weights: none
database: none
```

### Citation

```bibtex
@misc{reactioncatalog,
  title = {{ZymeForge} reaction catalog registration},
  note = {Legacy operation reaction\_catalog, version 1.0.0}
}
```
