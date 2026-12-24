# Sequence eligibility

## Overview

Partial migration of `sequence_eligibility`. This reader reconciles software evaluation logs for a single archived snapshot. It returns counts by model and omits individual record numbers. It makes no admission decisions.

## Background

The legacy registration `exact-model-input-admission-1` distinguishes `NOT_EVALUATED` from a scientific negative. Its manifest describes per-model exclusions without a standalone archive schema. This package introduces **archive JSON v1** for independent reconciliation. The fields, numeric record keys, `EVALUATED` label and null convention are local choices.

## Applications

Check for repeated exports, inconsistent entries and gaps in recorded states. Keep snapshots separate so that changes over time do not appear as conflicts.

## Installation

Tested with Python 3.13.12 on Linux x86_64. Reuse Python 3.10 or newer from the toolkit directory.

```bash
PYTHON_BIN="$(command -v python)" ./install.sh --check
```

For a clean installation, configure HTTPS_PROXY for your approved proxy and choose a new Conda prefix. An explicit TOOL_PREFIX takes precedence over PYTHON_BIN.

```bash
TOOL_PREFIX="$HOME/.conda/envs/enzyme-admission-archive" ./install.sh
```

## Model weights and dependencies

Only the Python standard library is needed at runtime. The [Conda requirements](requirements.txt) select Python 3.13. No model files, external databases, runtime downloads or caches are used.

## Python API

[api.py](api.py) exposes `run(entries: list[Entry]) -> dict`. It raises `ValueError` for invalid entries. The same arguments to `call` return an envelope with `tool`, `ok` and either `result` or an `error` message. The CLI accepts one request on standard input and exits with 1 on an invalid request.

## Input parameters

| Argument | Type | Required | Default | Range and units | Native option and effect |
|---|---|---|---|---|---|
| entries | array | yes | none | 1 to 4096 rows | Single snapshot in source order |
| entries[].record | integer | yes | none | 1 to 2147483647 | Archive-local key shared across models |
| entries[].model | string | yes | none | 1 to 64 ASCII characters | Case-sensitive label beginning with a letter or digit, then letters, digits, periods, underscores or hyphens |
| entries[].state | string or null | yes | none | EVALUATED, NOT_EVALUATED or null | Logged state, with explicit null for missing data |

## Output parameters

| Field | Type | Units | Meaning and missing values |
|---|---|---|---|
| operation | string | none | Always reconcile_archive |
| inference_executed | boolean | none | Always false |
| rows | integer | rows | Total before reconciliation |
| duplicate_rows | integer | rows | Extra occurrences of identical record, model and state triples |
| models | array | groups | Models in order of first appearance |
| models[].model | string | none | Original model label |
| models[].records | integer | records | Distinct records observed for this model |
| models[].evaluated | integer | records | Only EVALUATED logged |
| models[].not_evaluated | integer | records | Only NOT_EVALUATED logged |
| models[].missing | integer | records | Only null logged |
| models[].conflicts | integer | records | Multiple distinct states, including null alongside any known state |

## Usage examples

[example.py](example.py) reads [archive.json](examples/archive.json), a synthetic log created for this package. It wraps all seven rows in `entries` without changing values or order. The [matching request](examples/request.json) follows [schema.json](schema.json).

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

```python
from api import run
from example import request

report = run(**request)
assert report["input_count"] == 4
assert report["eligible_count"] == 1
assert report["ineligible_count"] == 3
```

## Advanced options

There are no optional settings. Exact repeats count once toward each model's records. Conflicting states contribute only to conflicts. For each model the four state counts sum to its distinct record count.

## Hardware requirements

One CPU process is sufficient. Memory grows with the number of distinct triples. Peak memory was not measured. No GPU is used.

## Limitations

An absent model and record pair contributes nothing. The reader has no expected roster from which to infer missing rows. It accepts no sequences and cannot establish whether any model ran. Legacy admission rules, filtering and exclusion reasons remain outside this migration.

## Troubleshooting

For an entry missing the state field, include `"state": null` when the log lacks a value. Reserve `NOT_EVALUATED` for an explicit archived statement. Check the source snapshot before interpreting a conflict.

## License

The [license record](license.yaml) documents the unresolved rights for the historical registration. The example contains synthetic data only. No original code, data or weights are bundled. Python is distributed under the [PSF license](https://docs.python.org/3/license.html).

## References

[Legacy inventory](../inventory.json) · [Source records](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: sequence_eligibility
legacy_category: candidate_filter
legacy_version: exact-model-input-admission-1
catalog_version: exact-model-input-admission-1
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.sequence_eligibility:sequence_eligibility
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references: []
reference_scope: No external source listed by the legacy catalog.
```

### License

```yaml
legacy_operation: sequence_eligibility
adapter: unverified
evidence: The old catalog lists no external source or license for the admission handler. No rights to supporting
  model metadata have been established.
weights: No weight file recorded for this registration.
data: Synthetic audit example created for this package. No third-party data supplied.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Local archive reader, tests, synthetic example, documentation and provenance records.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_sequence_eligibility,
  title = {{ZymeForge} legacy registration for {Sequence eligibility}},
  howpublished = {Legacy operation inventory},
  note = {Registration label exact-model-input-admission-1. Preflight record dated 2026-12-17.}
}
```
