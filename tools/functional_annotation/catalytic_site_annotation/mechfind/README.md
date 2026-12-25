# MechFind

![MechFind Banner](assets/banner.jpg)

**MechFind** is an automated mechanistic reasoning tool for predicting plausible multistep enzymatic reaction mechanisms connecting substrates to products. Built on a curated library of elementary electron-pushing and bond-rearrangement rules derived from the Mechanism and Catalytic Site Atlas (M-CSA), MechFind searches over chemical reaction graphs to enumerate chemically valid catalytic pathways and propose candidate active-site residue roles.

By systematically exploring known biochemical transformation templates rather than relying purely on sequence homology, MechFind supports mechanistic hypothesis generation for novel or promiscuous reactions, retrobiosynthetic pathway validation, and active-site design where understanding the underlying catalytic steps and intermediates is essential.

In ZymeKit, `mechfind` provides mechanistic pathway prediction when the MechFind source assets and rule tables are configured, alongside read-only inspection of archived MechFind notebook display outputs.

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

## Sources & Citation

**Source**:
- https://github.com/maranasgroup/MechFind

**Citation**:
```bibtex
},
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
