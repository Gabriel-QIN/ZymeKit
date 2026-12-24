# EasIFA 2.0 batch report inspection

## Overview

Check whether a saved EasIFA batch accounts for every reported record. The reader returns counts only. Sequence annotation remains **PENDING**.

## Background

The upstream `easifa_predict.py` stores successful records in `batch_results`, stores failed identifiers in `failed_ids` and writes three summary counts. The reader reconciles these lists and can also check array lengths. The previous registration used `2.0-sequence-only-cpu-cuda-2`. Its equivalence to catalog label `2.0-sequence-only-candidate-batch-1` is unverified.

## Applications

Detect incomplete exports, overlapping record IDs and truncated arrays. Check an archive after sensitive fields have been removed.

## Installation

Run these commands from this directory with Bash and Python 3.10 or newer on Linux x86_64. A nonempty `TOOL_PREFIX` selects `$TOOL_PREFIX/bin/python`, including for `--check`. Relative prefixes resolve from the caller's working directory. Without a prefix, the installer tries `PYTHON_BIN` if set, otherwise `python3`.

The `--check` option tests the selected interpreter without creating an environment. Reuse needs no proxy. A fresh Conda environment uses Python 3.13. Set `HTTPS_PROXY` for downloads or use `CONDA_OFFLINE=true` with a populated cache.

```bash
./install.sh --check
TOOL_PREFIX="$PWD/.env" ./install.sh
.env/bin/python example.py
```

## Model weights and dependencies

The [requirements](requirements.txt) contain no third-party packages. This reader requires no checkpoints, data directories, inference libraries, downloads or caches at runtime.

## Python API

`run(report: str, require_arrays: bool = False) -> dict` raises `ValueError` for malformed batches. `call` accepts the same parameters and returns `ok`, `tool` and either `result` or `error`. The command line reads a JSON request on standard input.

## Input parameters

| Argument | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| `report` | str | yes | — | Inline batch JSON, 1–1,000,000 characters. A leading Unicode BOM is allowed. |
| `require_arrays` | bool | no | false | Require both array fields under every successful record's `predictions` object. |

Each success has a unique string `id` and a positive signed 64-bit integer `sequence_length`. Failure IDs are distinct strings outside the success set. Counts must match the two lists. If present, `predictions.labels` and `predictions.probabilities` must each have one outer element per reported residue.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation`, `inference_executed` | str, bool | Always `inspect_report`, `false`. |
| `total`, `successful`, `failed` | int | Record counts reconciled with the input lists. |
| `reported_residues` | int | Sum of declared lengths for successful records. |
| `records_with_arrays`, `records_without_arrays` | int | Successful records with both arrays or with the predictions object removed. |

## Usage examples

The [redacted batch](examples/batch_results.json) retains the four lengths and counters from upstream `test/batch_results.json`. It replaces IDs and removes inputs and predictions. The [script](example.py) and [JSON request](examples/request.json) use these same metadata.

```python
from pathlib import Path
from api import run

batch = Path("examples/batch_results.json").read_text(encoding="utf-8")
summary = run(batch)
assert summary["reported_residues"] == 1586
assert summary["records_without_arrays"] == 4
```

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Advanced options

Use `require_arrays=True` to audit an unredacted export. The reader never returns any inputs, IDs, labels or probabilities.

## Hardware requirements

One CPU process. No GPU support is needed for this text operation. Peak memory is unmeasured.

## Limitations

The counts describe the archive. They establish neither model execution nor prediction quality. Array contents are opaque. Alternate exports using `failed_tasks` do not satisfy this format.

## Troubleshooting

If a count disagrees, compare the two lists to the original export. If array checks fail on redacted data, omit the entire predictions object and leave `require_arrays` at its default.

## License

The source project supplies an [MIT notice](LICENSE-EasIFA.txt). See the [license record](license.yaml) for the separate scope of weights and metadata.

## References

[EasIFA source](https://github.com/wangxr0526/EasIFA2.0_Core) · [Metadata](https://huggingface.co/xiaoruiwang/EasIFA2.0_Metadata) · [Source records and sample digest](links.yaml) · [Citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: easifa
legacy_category: function_prediction
legacy_version: 2.0-sequence-only-cpu-cuda-2
catalog_version: 2.0-sequence-only-candidate-batch-1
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
  weight_files: 1
references:
- https://github.com/wangxr0526/EasIFA2.0_Core
- https://huggingface.co/xiaoruiwang/EasIFA2.0_Metadata
reference_scope: Catalog references only. Online availability and release identity were not checked.
offline_report:
  repository: https://github.com/wangxr0526/EasIFA2.0_Core
  file: test/batch_results.json
  sha256: f8f3905f336212f1946dab064bb6bc444e798f82f0eb52aed2f642302c03eb36
  format_source: easifa_predict.py
  transformation: Retain counts and lengths, replace identifiers and remove payloads.
```

### License

```yaml
legacy_operation: easifa
adapter: Project terms apply to the independent report reader.
upstream: MIT
notice: LICENSE-EasIFA.txt
bundled_content: Redacted batch counters and lengths derived from test/batch_results.json.
weights: Not included. Separate terms unverified.
data: No upstream input sequences, reaction records or predictions included.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_easifa,
  title = {{ZymeForge} legacy registration for {EasIFA 2.0}},
  howpublished = {Legacy operation inventory},
  note = {Registration label 2.0-sequence-only-cpu-cuda-2. Preflight record dated 2026-12-17.}
}

@misc{easifa2_batch,
  author = {{EasIFA Team}},
  title = {{EasIFA 2.0 Core} batch report},
  url = {https://github.com/wangxr0526/EasIFA2.0_Core},
  note = {Format and sample from easifa\_predict.py and test/batch\_results.json}
}
```
