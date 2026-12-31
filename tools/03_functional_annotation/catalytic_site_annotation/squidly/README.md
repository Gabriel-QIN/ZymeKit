# Squidly

![Squidly Banner](assets/banner.jpg)

**Squidly** is a sequence-based deep-learning method for identifying enzyme catalytic residues directly from amino acid sequences without requiring an input 3D protein structure.

Squidly combines ESM-2 3B protein language model residue embeddings with a biology-informed contrastive representation learning framework and a bidirectional LSTM (BiLSTM) classifier trained on CataloDB, separating rare catalytic residues from structurally conserved non-catalytic sites.

In enzyme discovery and engineering, Squidly scales catalytic-residue discovery across large uncharacterized sequence databases where experimental structures or close homologs are unavailable, helping verify intact catalytic machinery in candidate sequences.

**In ZymeKit:** The registered schema and default interface audit an archived Squidly `families_results.csv` benchmark table (`report`, `atol`), checking group coverage and F1 arithmetic to return aggregate file-quality counts with no model inference. Standalone Python usage in `api.py` also provides an optional `predict_residues` function when Squidly checkpoints and ESM-2 3B weights are configured.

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

## Sources & Citation

**Source**:
- https://github.com/WRiegs/Squidly
- https://huggingface.co/WillRieger/Squidly
- https://doi.org/10.1101/2025.06.13.659624

**License**: MIT

**Citation**:
```bibtex
@article{rieger2025squidly,
  author = {Rieger, William J. F. and Boden, Mikael and Arnold, Frances and Mora, Ariane},
  title = {{Squidly}: Enzyme Catalytic Residue Prediction Harnessing a Biology-Informed Contrastive Learning Framework},
  journal = {bioRxiv},
  year = {2025},
  doi = {10.1101/2025.06.13.659624}
}
```
