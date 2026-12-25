# EnzGFM

![EnzGFM Banner](assets/banner.jpg)

**EnzGFM** (Enzyme Generative Foundation Model) is a 650M-parameter enzyme-specific protein language model pretrained on large-scale curated enzyme sequence corpora to capture catalytic sequence motifs and family structure.

Specializing its representation space on catalytic proteins rather than general protein collections, EnzGFM learns contextual residue representations tailored to enzyme functional families, active-site sequence constraints, and catalytic property modeling.

In enzyme discovery and engineering, EnzGFM representations support downstream functional classification, catalytic property prediction, and sequence-level analysis across diverse enzyme families.

**In ZymeKit:** The registered schema and default interface perform read-only chronological auditing of an archived `trainer_state.json` log (`report`, `require_final_event`), returning event counts and step bounds without executing model training or inference. Standalone Python usage in `api.py` also includes an optional `embed_sequence` (`operation="embed"`) function when local EnzGFM 650M weights and source files are configured.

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

## Sources & Citation

**Source**:
- https://github.com/DeepBxM/EnzGFM
- https://doi.org/10.1038/s41467-026-75283-3
- https://zenodo.org/records/22042585

**Citation**:
```bibtex
@article{wang2026enzgfm,
  author = {Wang, Chong and Li, Mengyao and Geng, Shaolei and Li, Weidong and Zhou, Xuezhi and Wang, Yu Guang and Yu, Yi and Wang, Tianyun and Shen, Yiqing},
  title = {An enzyme-specific protein language model for catalytic property prediction},
  journal = {Nature Communications},
  year = {2026},
  doi = {10.1038/s41467-026-75283-3}
}
```
