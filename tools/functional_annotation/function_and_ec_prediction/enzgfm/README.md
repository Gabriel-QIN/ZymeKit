# EnzGFM trainer-state inspection

## Overview

Check the ordering and coverage of an archived EnzGFM event log. Only step metadata and counts are returned. Embedding extraction remains **PENDING**.

## Background

The EnzGFM 650M archive includes a `trainer_state.json` file. Distinct log events can share a step number. A well-ordered history can also end before the recorded global step.

## Applications

Detect reordered event histories, events beyond the declared bounds, and exports missing their final event. Report repeated step numbers separately from the total number of events.

## Installation

Run these commands from this directory with Bash and Python 3.10 or newer on Linux x86_64. A nonempty `TOOL_PREFIX` selects `$TOOL_PREFIX/bin/python`, including for `--check`. Relative prefixes resolve from the caller's working directory. Without a prefix, the installer tries `PYTHON_BIN` if set, otherwise `python3`.

The `--check` option tests the selected interpreter without creating an environment. Reuse needs no proxy. A fresh Conda environment uses Python 3.13. Set `HTTPS_PROXY` for downloads or use `CONDA_OFFLINE=true` with a populated cache.

```bash
./install.sh --check
TOOL_PREFIX="$PWD/.env" ./install.sh
.env/bin/python example.py
```

## Model weights and dependencies

The [reader](requirements.txt) uses the Python standard library. It requires no checkpoint, model code or tokenizer, and performs no network requests.

## Python API

`run(report: str, require_final_event: bool = False) -> dict` raises `ValueError` for invalid event order or fields. `call` accepts identical arguments and returns `ok`, `tool` and either `result` or `error`.

## Input parameters

| Argument | Type | Required | Default | Range and effect |
|---|---|---|---|---|
| `report` | str | yes | — | Inline JSON, 1–1,000,000 characters. A leading BOM is allowed. |
| `require_final_event` | bool | no | false | Require at least one event and a final step equal to `global_step`. |

The report must contain `global_step` and a `log_history` list of objects with `step`. If present, `max_steps` bounds `global_step`. Steps are nonnegative signed 64-bit integers. Event steps must never decrease or exceed the recorded global step. Nonfinite values and duplicate JSON keys are rejected.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation`, `inference_executed` | str, bool | Fixed at `inspect_report`, `false`. |
| `global_step` | int | Step number reported in the archive. |
| `events`, `distinct_steps` | int | Event count and number of distinct logged steps. |
| `additional_events` | int | Sum of events beyond the first at each step. |
| `first_step`, `last_step` | int or null | Chronological bounds, both null for an empty list. |
| `has_final_event` | bool | Whether there is an event at `global_step`. |

## Usage examples

The [excerpt](examples/trainer_state.json) contains the original global step and the first five event step numbers only. The [script](example.py) and [JSON request](examples/request.json) use this deliberately incomplete history.

```python
from pathlib import Path
from api import run

text = Path("examples/trainer_state.json").read_text(encoding="utf-8")
summary = run(text)
assert summary["distinct_steps"] == 3
assert summary["additional_events"] == 2
assert not summary["has_final_event"]
```

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Advanced options

Use `require_final_event=True` only when checking an export known to include its final event. Leave it off for fragments and sparsely logged archives.

## Hardware requirements

One CPU process. Peak memory is unmeasured. This reader makes no use of GPUs.

## Limitations

Log chronology cannot establish model identity, training quality, embedding correctness or availability of a prediction head. The operation does not load parameters, train a model or return metrics.

## Troubleshooting

A decreasing step can indicate logs concatenated in the wrong order. Preserve the original order when exporting from a single state file. Do not reject repeated steps solely because two event types share the same step.

## License

Only factual event metadata are included. Source, training data and weight redistribution terms are unverified and recorded separately in the [license record](license.yaml).

## References

[EnzGFM source](https://github.com/DeepBxM/EnzGFM) · [Zenodo record](https://zenodo.org/records/22042585) · [Archive digest](links.yaml) · [Citation](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: enzgfm
legacy_category: function_prediction
legacy_version: 650M
catalog_version: 650M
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
  weight_files: 1
references:
- https://github.com/DeepBxM/EnzGFM
- https://zenodo.org/records/22042585
reference_scope: Catalog references only. Online availability and release identity were not checked.
offline_report:
  file: trainer_state.json
  sha256: 1084f0e1269295a2b58884ffef8640ab404e914657c9c1b324cf546f12cd988e
  transformation: Keep only global_step and the step field of the first five events.
  identity: Correspondence to a specific Zenodo version has not been independently verified.
```

### License

```yaml
legacy_operation: enzgfm
adapter: Project terms apply to this independent metadata reader.
upstream: Unverified. No upstream implementation included.
weights: Not included. Separate terms unverified.
data: No training examples, model parameters or metric values included.
bundled_content: Global step and first five logged step numbers only.
sources: links.yaml
```

### Citation

```bibtex
@misc{zymeforge_enzgfm,
  title = {{ZymeForge} legacy registration for {EnzGFM}},
  howpublished = {Legacy operation inventory},
  note = {Registration label 650M. Preflight record dated 2026-12-17.}
}

@misc{enzgfm_software,
  title = {{EnzGFM} software},
  url = {https://github.com/DeepBxM/EnzGFM},
  note = {Related deposit at https://zenodo.org/records/22042585}
}
```
