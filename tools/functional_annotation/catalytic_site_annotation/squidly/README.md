# Squidly family benchmark inspection

## Overview

Inspect an existing `families_results.csv` for missing groups, inconsistent support counts and arithmetic discrepancies. The standalone operation returns aggregate counts. Model migration remains **PENDING**.

## Background

The Squidly revision includes a table indexed by run, model and family. Multiple runs in this table refer to the same evaluation set, so each family has a common support count. This file format differs from a per-residue ensemble output.

## Applications

Check a copied benchmark table for lost rows or arithmetic drift after decimal rounding. The check cannot identify omitted groups if an entire label disappears from the file.

## Installation

Run these commands from this directory with Bash and Python 3.10 or newer on Linux x86_64. A nonempty `TOOL_PREFIX` selects `$TOOL_PREFIX/bin/python`, including for `--check`. Relative prefixes resolve from the caller's working directory. Without a prefix, the installer tries `PYTHON_BIN` if set, otherwise `python3`.

The `--check` option tests the selected interpreter without creating an environment. Reuse needs no proxy. A fresh Conda environment uses Python 3.13. Set `HTTPS_PROXY` for downloads or use `CONDA_OFFLINE=true` with a populated cache.

```bash
./install.sh --check
TOOL_PREFIX="$PWD/.env" ./install.sh
.env/bin/python example.py
```

## Model weights and dependencies

This [standard-library reader](requirements.txt) uses Python's CSV parser and math functions. No model weights, data services, runtime downloads or GPU libraries are required. A new Conda environment uses Python 3.13.

## Python API

`run(report: str, atol: float = 1e-9) -> dict` raises `ValueError` for malformed input. `call` accepts the same parameters and returns `ok`, `tool` and `result` or `error`. The command line reads the same request from standard input.

## Input parameters

| Argument | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| `report` | str | yes | — | Inline CSV text, 1–1,000,000 characters. A leading BOM is allowed. |
| `atol` | float | no | 1e-9 | Absolute F1 tolerance in fraction units from 0 to 1. |

Columns in order are `run,model,family,precision,recall,f1,support`. A leading unnamed pandas index is ignored. The first three columns form a unique key after trimming. Metrics are fractions in [0, 1]. Support is a nonnegative integer of at most 18 decimal digits. Blank lines are ignored.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation`, `inference_executed` | str, bool | Fixed at `inspect_report`, `false`. |
| `rows`, `runs`, `models`, `families` | int | Number of records and unique labels in each dimension. |
| `missing_combinations` | int | Product of the three observed dimension sizes minus the number of rows. |
| `f1_mismatches` | int | Number of rows whose absolute F1 discrepancy exceeds the tolerance. |
| `atol` | float | Applied tolerance. Relative tolerance is zero. |

## Usage examples

The [CSV](examples/families_results.csv) is the unmodified table from `revision/output/families_results.csv`. The [script](example.py) and [JSON request](examples/request.json) use the original order and values.

```python
from pathlib import Path
from api import run

csv_text = Path("examples/families_results.csv").read_text(encoding="utf-8")
report = run(csv_text, atol=1e-9)
assert report["rows"] == 36
assert report["f1_mismatches"] == report["missing_combinations"] == 0
```

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Advanced options

The check computes the harmonic mean of precision and recall, defining F1 as zero when both are zero. A larger absolute tolerance can accommodate rounded exports. An arithmetic discrepancy is counted and returned. A duplicate group or contradictory support count raises an error.

## Hardware requirements

One CPU process. Peak memory is unmeasured. No GPU operation is exposed.

## Limitations

The reader cannot confirm dataset identity, run the ensemble, derive per-residue annotations or compare models for selection. Legacy labels `0.1.0-3B-cpu-cuda-2` and `0.1.0-3B` have no proven equivalence.

## Troubleshooting

If support varies within a family, check whether the file combines different test sets. If arithmetic disagrees, confirm the source uses the harmonic mean of the reported fractions.

## License

The repository ships an [MIT notice](LICENSE-Squidly.txt). The [license record](license.yaml) identifies the bundled CSV. Redistribution terms specific to the table have not been verified. Model files are distributed separately.

## References

[Squidly source](https://github.com/WRiegs/Squidly) · [Model collection](https://huggingface.co/WillRieger/Squidly) · [File digest](links.yaml) · [Citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: squidly
legacy_category: function_prediction
legacy_version: 0.1.0-3B-cpu-cuda-2
catalog_version: 0.1.0-3B
inventory: ../inventory.json
manifest_sources:
- method.yaml
- tool.yaml
entry_type: registry
legacy_handler: zymeforge.harness.structure_annotation_tools:annotate_sequence
entrypoint_sha256: null
preflight:
  date: '2026-12-17'
  result: preflight_ready
inventory_observations:
  runtime: programs
  weight_files: 3
references:
- https://github.com/WRiegs/Squidly
- https://huggingface.co/WillRieger/Squidly
reference_scope: Catalog references only. Online availability and release identity were not checked.
offline_report:
  repository: https://github.com/WRiegs/Squidly
  file: revision/output/families_results.csv
  sha256: 15147a9bdcba44f7d59ab10b3ad3b6f4e467825674285d07c464ea11fe3bbb92
  transformation: Original CSV retained without changes.
```

### License

```yaml
legacy_operation: squidly
adapter: Project terms apply to the independent CSV reader.
upstream: MIT
notice: LICENSE-Squidly.txt
bundled_content: The repository table revision/output/families_results.csv, unchanged.
data: Repository MIT notice included. Redistribution terms specific to the CSV have not been verified. No separate source datasets included.
weights: Not bundled. Model collection terms not verified.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_squidly,
  title = {{ZymeForge} legacy registration for {Squidly}},
  howpublished = {Legacy operation inventory},
  note = {Registration label 0.1.0-3B-cpu-cuda-2. Preflight record dated 2026-12-17.}
}

@misc{squidly_benchmark,
  author = {Rieger, William},
  title = {{Squidly} family benchmark},
  url = {https://github.com/WRiegs/Squidly},
  note = {revision/output/families\_results.csv}
}
```
