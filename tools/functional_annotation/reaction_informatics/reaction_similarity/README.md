# Reaction text comparison

## Overview

Compare two supplied reaction SMILES using overlapping character windows. The output contains the distinct window counts, intersection size, union size and Jaccard index.

## Background

An n-gram is a run of `n` consecutive characters. Each distinct n-gram contributes once per string. The Jaccard index divides the intersection size by the union size. This measure describes character overlap only. It carries no information about experimental activity or predicted function.

## Applications

Check how two short text exports differ when a writer changes delimiters or component order. Compare the previous two-character representation with literal character windows on the same pair.

## Installation

To verify an existing environment offline, run these commands from this directory.

```bash
export PYTHON_BIN="$(command -v python3)"
./install.sh --check
"$PYTHON_BIN" example.py
```

Running `./install.sh` with no options reuses a compatible interpreter. To create or reuse a Conda prefix, set `HTTPS_PROXY` for package downloads and run the following commands.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-reaction-text"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment.

## Model weights and dependencies

Python 3.10 or later and its standard library suffice. The [Conda specification](requirements.txt) selects Python 3.13 and can serve all three reaction text tools. No weights, databases or network access are needed at runtime.

## Python API

`run(first: str, second: str, n: int = 2, mode: str = "legacy") -> dict` compares the two records. `call` has the same parameters and returns `ok`, `tool` and either `result` or `error`. See [api.py](api.py) and [schema.json](schema.json).

## Input parameters

| Parameter | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| first | str | yes | — | First reaction string, 4–240 printable ASCII characters. |
| second | str | yes | — | Second reaction string, 4–240 printable ASCII characters. |
| n | int | no | 2 | 1–8 characters per overlapping window. Each prepared string must contain at least `n` characters. |
| mode | str | no | legacy | `legacy` sorts components within each side, removes dots and joins the sides with one `>`. `literal` keeps all input characters in order. |

Each record has the form `reactants>>products` with one or more letters per dot-separated component. Omit whitespace, titles and a separate agent field.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| n | int | Applied window width in characters. |
| mode | str | Applied text preparation rule. |
| distinct_counts | list[int] | Number of distinct windows in each string in input order. |
| intersection_count | int | Number of distinct windows present in both strings. |
| union_count | int | Number of distinct windows present in either string. |
| jaccard | float | Unitless fraction from 0 to 1. A larger value means more overlap between character sets. |

## Usage examples

The [first record](examples/first.rsmi) reuses the DRFP teaching example. The [second record](examples/second.rsmi) changes the product text. Both are illustrative ethanol-related records with reagents and byproducts omitted. The [example script](example.py) reads one ASCII line from each file in order and removes the line endings. Compare the [request](examples/request.json) with the [recorded result](examples/response.json).

```bash
python example.py
python api.py < examples/request.json
```

```python
from api import run
from example import request

result = run(**request)
assert result["intersection_count"] == 5 and result["union_count"] == 10
assert result["jaccard"] == 0.5
```

## Advanced options

With `mode="literal"`, the same pair shares six of eleven distinct two-character windows. The two consecutive direction symbols create an additional shared window. With `n=3` and default preparation, the pair shares four of eleven distinct windows.

## Hardware requirements

Tested on Linux x86-64 with Python 3.13.12 and CUDA hidden. Both inputs and sets fit in memory. Peak memory is unknown.

## Limitations

Different strings may share every distinct n-gram. Legacy mode can also lose component boundaries. No chemical validation, database retrieval or ranking is performed. The result cannot establish molecular equivalence or biological function.

## Troubleshooting

If a window is too wide, inspect the prepared length. Legacy preparation shortens the text by at least one character. A zero score means both strings had windows but shared none.

## License

The synthetic records require no external dataset. This adapter contains no legacy dispatcher. See [license metadata](license.yaml) and the [Python license](https://docs.python.org/3/license.html) before redistribution.

## References

[Legacy registration and set operations](links.yaml) · [Software citation](cite.bib) · [Regression tests](test_api.py)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.tools:reaction_similarity
legacy_operation: reaction_similarity
legacy_version: local-ngram-1.0.0
legacy_reference: https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/database_retrieval/reaction_similarity
legacy_dispatcher_sha256: 5dcb17faaeea34b5bb005a504fa0b6470f15e88b43b9f39e263e94ec34856f54
set_operations: https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset
```

### License

```yaml
adapter: No separate license declared
example: Two illustrative reaction strings. The first reuses the bundled DRFP text.
legacy_code: Not bundled
dependencies:
  python: https://docs.python.org/3/license.html
weights: none
database: none
```

### Citation

```bibtex
@misc{reactionsimilarity,
  title = {{ZymeForge} character n-gram reaction registration},
  note = {Legacy operation reaction\_similarity, version local-ngram-1.0.0}
}
```
