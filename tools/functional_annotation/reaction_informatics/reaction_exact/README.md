# Exact reaction text deduplication

## Overview

Deduplicate a small list of supplied reaction SMILES. Keep each first occurrence in file order and return the line number of the first matching entry for every input line.

## Background

By default the comparison uses case-sensitive text, including punctuation and direction. Optional component ordering sorts complete dot-separated strings independently on each side of `>>` to form a comparison key. Repeated components remain in the key. The first original spelling is always retained.

## Applications

Audit repeated lines after joining small local files. Check whether two textual records differ only by the order of components on one side.

## Installation

From the toolkit directory, verify a compatible Python environment offline.

```bash
export PYTHON_BIN="$(command -v python3)"
./install.sh --check
"$PYTHON_BIN" example.py
```

With no options, `./install.sh` uses the existing interpreter when available. For an isolated environment, configure `HTTPS_PROXY` before Conda downloads and use the commands below. The installer reuses a compatible existing prefix.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-reaction-text"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment.

## Model weights and dependencies

The standalone implementation uses the Python 3.10+ standard library. The [Conda specification](requirements.txt) selects Python 3.13. The local reaction text tools can share a single prefix. No chemistry toolkit, data index, checkpoint or remote service is required.

## Python API

`run(reactions: list[str], ignore_component_order: bool = False) -> dict` returns an ordered deduplication report. `call` accepts the same arguments and returns `ok`, `tool` and either `result` or `error`. See [api.py](api.py) and [schema.json](schema.json).

## Input parameters

| Parameter | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| reactions | list[str] | yes | — | 1–128 reaction strings in line order. Each contains 4–240 printable ASCII characters in `reactants>>products` form. |
| ignore_component_order | bool | no | false | When true, compare the sorted text of components on each side. The output preserves original text. |

Each component must contain at least one letter. Omit whitespace, record names, empty components and separate agent fields.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| input_count | int | Number of original lines. |
| duplicate_count | int | Count of all occurrences after the first in each group. |
| unique_reactions | list[str] | Original spelling of each first occurrence, in file order. |
| first_lines | list[int] | One-based input line of the first occurrence for each original row, including repeats. |
| ignore_component_order | bool | Applied comparison mode. |

## Usage examples

The [reaction file](examples/reactions.rsmi) contains five illustrative lines, including repeats and alternative spellings of ethanol. The examples omit reagents and byproducts. The [example reader](example.py) removes line endings, preserving every other character and the order of records. Compare the [JSON request](examples/request.json) and [recorded result](examples/response.json).

```bash
python example.py
python api.py < examples/request.json
```

```python
from api import run
from example import request

result = run(**request)
assert result["first_lines"] == [1, 2, 1, 4, 2]
assert result["duplicate_count"] == 2
```

## Advanced options

When `ignore_component_order=True`, the comparison key merges two lines that differ only by exchanging the order of their dot-separated components. `CCO` and `OCC` still differ. A repeated component still changes the key. See the [component order test](test_api.py).

## Hardware requirements

Tested on Linux x86-64 CPU with Python 3.13.12 and CUDA hidden. The list and comparison keys stay in memory. Peak memory is unknown.

## Limitations

This operation has no configured database or legacy retrieval result. The parser checks the text layout. It cannot establish structure equivalence, atom mapping, reaction balance or biological function.

## Troubleshooting

Blank lines produce an error so positions always correspond to input line numbers. A reported duplicate count of zero can be correct for equivalent molecules written with different atom order. Keep original text when investigating such differences.

## License

The illustrative strings are synthetic. The legacy dispatcher is absent from this adapter. See [license metadata](license.yaml) and the [Python license](https://docs.python.org/3/license.html) before redistributing.

## References

[Source and comparison rules](links.yaml) · [Software citation](cite.bib) · [Regression tests](test_api.py)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.tools:reaction_exact
legacy_operation: reaction_exact
legacy_version: local-exact-1.0.0
legacy_reference: https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/database_retrieval/reaction_exact
legacy_dispatcher_sha256: 9f91ee3e531e5a347f75522e10c698dd532f3fd2c638e494ba2372377cf918ca
text_comparison: https://docs.python.org/3/reference/expressions.html#comparisons
```

### License

```yaml
adapter: No separate license declared
example: Synthetic reaction lines with intentional repetitions and alternate text
legacy_code: Not bundled
dependencies:
  python: https://docs.python.org/3/license.html
weights: none
database: none
```

### Citation

```bibtex
@misc{reactionexact,
  title = {{ZymeForge} exact reaction registration},
  note = {Legacy operation reaction\_exact, version local-exact-1.0.0}
}
```
