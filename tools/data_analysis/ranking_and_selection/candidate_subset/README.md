# Ordered record subset

## What It Does

Ordered record subset is a lightweight, deterministic JSON selection utility for extracting an exact list of candidate entries from a structured table while preserving caller-specified order and nested metadata. It avoids silent drops or accidental reordering when passing shortlisted enzyme variants between analysis stages.

In ZymeKit, the standalone API indexes supplied JSON records by `candidate_id`, copies the requested entries in the exact requested order, and fails the entire request if any requested ID is missing.

## How It Works

The implementation constructs an in-memory lookup dictionary keyed by `candidate_id` over the provided JSON record list, then iterates through the requested ID list to return detached deep copies of each matched record. Any missing identifier triggers an explicit error so downstream pipelines never silently proceed on an incomplete subset.

## Applications

Extract an explicitly named subset from a local table while preserving nested metadata.

## Installation

Run these commands from the toolkit directory on Linux x86_64. Install Conda and set HTTPS_PROXY for package downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-candidate_subset"
./install.sh
./install.sh --check
```

Both commands resolve a relative `TOOL_PREFIX` from the caller’s working directory. An explicit prefix selects Python from its `bin` directory and overrides `PYTHON_BIN`. Reuse requires no proxy. The `--check` option never creates an environment. With `TOOL_PREFIX` unset, `--check` accepts `PYTHON_BIN` to select an existing interpreter.

## Model weights and dependencies

The [Conda specification](requirements.txt) uses Python 3.13 with the Python standard library. No weights or remote services are needed.

## Python API

`run(candidates: list[dict], candidate_ids: list[str]) -> dict` returns the result directly. Use `call` with the same arguments for a structured response with `ok`, `tool` and either `result` or `error`.

## Input parameters

| Name | Type | Default | Meaning and constraints |
|---|---|---|---|
| candidates | list[dict] | required | 1–10,000 JSON records, each with a unique candidate_id of 1–256 characters |
| candidate_ids | list[str] | required | 1–10,000 unique exact IDs present in the table, in the desired order |

## Output parameters

| Name | Type | Meaning |
|---|---|---|
| selected_ids | list[str] | Requested IDs in order |
| candidates | list[dict] | Independent copies of the selected records |

## Usage examples

The input is a [JSON array of records](examples/records.json). The ordered ID list in the script selects records by name.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

rows = [{"candidate_id": "a"}, {"candidate_id": "b"}]
assert run(rows, ["b", "a"])["candidates"] == rows[::-1]
```

Compare the [request](examples/request.json) and [sample output](examples/response.json).

## Advanced options

Nested arrays and objects are copied so changes to a returned record leave the source unchanged.

## Hardware requirements

Local CPU only. Inputs and results reside in memory. No GPU is required.

## Limitations

The operation selects exact IDs only. There is no scoring, cross-run lookup or branch authorization. Provide only records the caller is authorized to access.

## Troubleshooting

Check spelling, case, whitespace and duplicate IDs in both lists.

## License

The original service is a behavioral reference. Its code is absent from this package. Review the [license metadata](license.yaml) before redistribution.

## References

[Legacy handler and dependency](links.yaml) · [Software citation](cite.bib) · [Input and output schema](schema.json)

## Sources, License, and Citation

### Sources

```yaml
legacy_handler: zymeforge.harness.reference_selection:candidate_subset
legacy_operation: candidate_subset
legacy_version: exact-dependency-subset-1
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
@misc{candidate_subset,
  title = {ZymeForge candidate subset},
  note = {Legacy operation exact-dependency-subset-1}
}
```
