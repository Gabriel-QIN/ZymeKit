# CLEAN archived label agreement

## Overview

The `clean_ec_filter` package compares two existing archives and returns aggregate multi-label agreement. This is a partial migration. The historical filter remains unimplemented.

## Background

The catalog recorded a reference selection script under `clean-reference-top1-2`. Its preflight on 2026-12-17 did not establish an independent runtime. This separate benchmark joins archived CLEAN rows to annotations by exact identifier after trimming outer whitespace.

## Applications

Audit an archived benchmark with a known annotation snapshot. Use the same identifier namespace and dataset release for both inputs.

## Installation

Use Python 3.10 or later. Tested on Linux with Python 3.13.12. The installer uses an existing interpreter and runs [the tests](test_api.py) offline. It requires no downloads or proxy. Select an existing Conda prefix with `TOOL_PREFIX` or use the following commands from this directory.

```bash
PYTHON_BIN="$(command -v python3)" ./install.sh --check
python3 -m venv .venv
TOOL_PREFIX=.venv ./install.sh
```

## Model weights and dependencies

Only the Python standard library is required. No model, weights, database or cache are loaded.

## Python API

[api.py](api.py) exposes `run(report: str, truth: str) -> dict`. Invalid archives raise `ValueError`. The same arguments to `call` return `ok`, `tool` and either `result` or a generic `error`.

## Input parameters

| Argument | Type | Required | Format |
|---|---|---|---|
| `report` | str | yes | Headerless CLEAN CSV. Each ID can have zero or more `EC:label/distance` fields. |
| `truth` | str | yes | TSV containing only the `Entry` and `EC number` columns of an annotated CLEAN archive. Use semicolons between labels. |

Supply 1 to 1,000,000 characters per input. Omit the sequence column. Both tables must cover the same two or more unique entries. Each entry needs at least one truth label. Repeated labels are invalid. Blank lines in the data are ignored.

## Output parameters

All scores range from zero to one. Higher values indicate greater agreement. The micro scores pool label occurrences across entries. A shared occurrence requires both the identifier and the four-part label to agree.

| Field | Type | Meaning |
|---|---|---|
| `operation` | string | Always `evaluate_archived_labels`. |
| `inference_executed` | boolean | Always false. |
| `records` | integer | Number of paired records. |
| `exact_match` | number | Fraction of entries with identical label sets. |
| `micro_precision` | number or null | Shared occurrences divided by reported occurrences. Undefined for an entirely unlabelled report. |
| `precision_reason` | string or null | Explanation when precision is undefined. |
| `micro_recall` | number | Shared occurrences divided by annotated occurrences. |
| `micro_f1` | number | Twice the shared count divided by the sum of both occurrence counts. |

## Usage examples

[example.py](example.py) reads the synthetic [report](examples/archive.csv) and [annotation table](examples/annotations.tsv) as text to form [the request](examples/request.json). Run `python example.py` or `python api.py < examples/request.json`. The files deliberately differ in row order. Three of four reported occurrences match among five annotations.

```python
from api import run
from example import request

summary = run(**request)
assert summary["input_count"] == 3
assert summary["retained_count"] == 2
assert summary["rejected_count"] == 1
```

## Advanced options

There are no tunable settings. Distances must be finite and nonnegative and have no influence on agreement. Dashes in partial labels are literal. No hierarchy or probability conversion is applied.

## Hardware requirements

CPU only. Memory scales with both archives. Peak memory was not measured.

## Limitations

The output contains no identifiers or individual decisions. Aggregate statistics alone do not provide a formal privacy guarantee. The benchmark cannot establish model identity, execute inference or reproduce legacy filtering.

## Troubleshooting

If the archives disagree on coverage, check for duplicate or missing entries. Preserve an unannotated report row as its identifier alone. See the [schema](schema.json).

## License

The example tables are original synthetic fixtures. The previous script and external data have unverified redistribution terms. See [license metadata](license.yaml).

## References

The report follows the [CLEAN project](https://github.com/tttianhao/CLEAN) export convention. The truth table uses the first two columns of its tab-delimited `split100.csv` layout. No original records are bundled.

[Legacy registration](https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/clean_ec_filter) · [Source records and digest](links.yaml) · [Registration citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: clean_ec_filter
legacy_category: candidate_filter
legacy_version: clean-reference-top1-2
catalog_version: clean-reference-top1-2
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: script
legacy_handler: zymeforge.harness.reference_selection:clean_ec_filter
entrypoint_sha256: 3ee0a61d2f69f1cbd2e8cf1cb3584a4dba0aba902027b0b7c14dcbc7c72610f2
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: unconfirmed
  weight_files: 0
references:
- https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/sequence_filter/clean_ec_filter
reference_scope: Catalog references only. Online availability and release identity were not checked.
```

### License

```yaml
legacy_operation: clean_ec_filter
adapter: unverified
evidence: The manifest lists a ZymeForge source location. It supplies no verified license for the decision script
  or inherited classification records.
weights: No weight file recorded for this registration.
data: Original synthetic CSV and TSV examples. External archive licenses remain unverified.
redistribution: No license grant inferred from the registry or catalog.
bundled_content: Standalone aggregate benchmark, tests, synthetic fixtures and provenance records.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_clean_ec_filter,
  title = {{ZymeForge} legacy registration for {CLEAN EC filter}},
  howpublished = {Legacy operation inventory},
  note = {Registration label clean-reference-top1-2. Preflight record dated 2026-12-17.}
}
```
