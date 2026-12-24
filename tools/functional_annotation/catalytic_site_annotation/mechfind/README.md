# MechFind notebook display reader

## Overview

Count rows, repeated rows, entries and distinct strings in one saved MechFind notebook display. The reader returns aggregate counts and never executes notebook cells.

## Background

In the archived example, a stream mentions 11 solutions while a separate display contains 10 rows. The display alone determines the counts. A row is an ordered list of strings.

## Applications

Compare the shape of an archived display with a redacted copy. Matching counts cannot establish that the values agree.

## Installation

Use Python 3.10 or newer. From this directory, check an existing interpreter on Linux with the following command.

```bash
PYTHON_BIN=python ./install.sh --check
```

For a separate Conda prefix, configure HTTPS_PROXY for downloads or use CONDA_OFFLINE=true with cached packages. An explicit TOOL_PREFIX overrides PYTHON_BIN.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-mechfind"
./install.sh
"$TOOL_PREFIX/bin/python" example.py
```

## Model weights and dependencies

The [requirements](requirements.txt) are limited to the Python standard library. The reader uses no checkpoint, rule table, Jupyter installation or external cache.

## Python API

[api.py](api.py) provides `run(report: str, cell_index: int = 2, output_index: int = 1) -> dict`. Invalid text or indexes raise ValueError. With the same arguments, `call` returns `ok`, `tool` and either `result` or `error`. See the [JSON schema](schema.json).

## Input parameters

| Argument | Type | Required | Default | Meaning |
|---|---|---|---|---|
| report | str | yes | — | Inline Jupyter v4 notebook JSON, 1 to 1,000,000 characters |
| cell_index | int | no | 2 | Zero-based index of a code cell |
| output_index | int | no | 1 | Zero-based index within the cell's outputs, including streams |

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| operation | str | Always `inspect_report` |
| inference_executed | bool | Always false |
| displayed_rows | int | Number of saved rows including empty ones |
| duplicate_rows | int | Repeated occurrences beyond each row's first appearance |
| entries | int | Total strings across rows |
| distinct_strings | int | Number of unique strings, compared exactly |
| row_widths | object | Counts of rows by width, with widths as decimal keys |

## Usage examples

The [saved display](examples/saved_display.ipynb) preserves row order, widths and string repetitions from MechFind_example.ipynb. The example uses opaque tokens and empty cell sources. Stream text and original values are omitted. [example.py](example.py) passes the entire UTF-8 notebook as text, as shown in the [JSON request](examples/request.json).

```python
from api import run
from example import request

result = run(**request)
assert result["displayed_rows"] == 10 and result["duplicate_rows"] == 0
assert result["entries"] == 36 and result["distinct_strings"] == 16
assert result["row_widths"] == {"3": 4, "4": 6}
assert result["inference_executed"] is False
```

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Advanced options

Both indexes refer to the saved file order. The reader joins text fragments in the selected `execute_result` object's `text/plain` field. It accepts an untruncated list of lists of nonblank, single-quoted strings without escapes or double quotes.

## Hardware requirements

CPU only. Memory grows with notebook size. Peak memory has not been measured.

## Limitations

A valid result describes the selected display only. The reader neither interprets identifiers nor runs a solver. The original MechFind operation remains pending.

## Troubleshooting

If the reader requests an execute_result, check the output index. In the example, index 0 is a stream and index 1 contains the display. An ellipsis in a truncated list requires a complete saved copy.

## License

The original notebook, code and rule data have unverified redistribution terms. Only the redacted pattern is included here. See the [license record](license.yaml).

## References

[MechFind repository](https://github.com/maranasgroup/MechFind) · [Notebook digest and historical registration](links.yaml) · [Citations](cite.bib) · [Tests](test_api.py)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: mechfind
legacy_category: function_prediction
legacy_version: fcc089623714dc85f6d1613855c607312b4a9a17
catalog_version: fcc089623714dc85f6d1613855c607312b4a9a17
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.requested_method_tools:predict_requested_method
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: python
  weight_files: 0
references:
- https://github.com/maranasgroup/MechFind
reference_scope: Historical registration and local archived example. No release identity was verified.
archived_example:
  filename: MechFind_example.ipynb
  sha256: 8d698dd73fbaaea3e38f44e5ad97c5f0423d3725d3f46c6c7d33f303d7bccd52
  display: 'cells[2].outputs[1].data["text/plain"]'
  bundled: examples/saved_display.ipynb
  transformation: Kept row order and equality pattern only. Removed source code, stream text and original values.
```

### License

```yaml
legacy_operation: mechfind
adapter: Independently written Python standard library reader.
evidence: No license grant identified for the archived notebook, upstream code or rules.
weights: None required or included.
data: Only the display shape and repetition pattern are retained using opaque tokens.
redistribution: Upstream redistribution terms remain unverified.
bundled_content: Reader, documentation, tests and a redacted display example.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_mechfind,
  title = {{ZymeForge} legacy registration for {MechFind}},
  howpublished = {Legacy operation inventory},
  note = {Registration label fcc089623714dc85f6d1613855c607312b4a9a17. Preflight record dated 2026-12-17.}
}

@misc{mechfind_display,
  title = {{MechFind} example notebook},
  author = {{Maranas Group}},
  howpublished = {https://github.com/maranasgroup/MechFind},
  note = {Archived MechFind\_example.ipynb, saved display only. See links.yaml for the file digest.}
}
```
