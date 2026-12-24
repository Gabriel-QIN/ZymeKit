# Seq2Tm measurement quality

## Overview

**Seq2Tm measurement quality** is a lightweight, zero-dependency CSV auditing utility for checking experimental melting-temperature ($T_m$) columns in archived benchmark tables. It parses the `measured_melting_temperature_c` field (and optional `unit`/`units` column) and summarizes missingness, distinct values, arithmetic mean, and sample or population standard deviation in degrees Celsius. This reader performs data-quality verification only and does not run temperature prediction models or compute prediction errors.

## Background

The legacy registration `seq2tm` identified a prediction adapter with the version label `official-v1.0.0-adapter-1`. The project benchmark table stores measured melting temperatures under `measured_melting_temperature_c`. The earlier service used `degC` for Celsius. This reader checks that explicit measurement column and, if present, an accompanying unit column.

## Applications

Identify incomplete or constant measurement columns before interpreting a historical report. Repeated numeric values count as separate observations. A constant column can be legitimate and says nothing about the accuracy of any model.

## Installation

Use Python 3.10 or later. The reader works with the standard library alone. From this directory, check an existing environment and run the example.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

Running `./install.sh` without a prefix reuses a compatible interpreter. To create a dedicated Python 3.13 Conda environment, set `HTTPS_PROXY` for downloads or use `CONDA_OFFLINE=true` with cached packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-seq2tm"
./install.sh
"$TOOL_PREFIX/bin/python" example.py
```

An explicit `TOOL_PREFIX` takes precedence over `PYTHON_BIN`. The check only runs local tests.

## Model weights and dependencies

The [Conda specification](requirements.txt) includes Python and pip. The numerical code uses the standard `csv` and `statistics` modules. No checkpoint, model package or database is accessed. Three historical weight files were recorded by the prior inventory. Their compatibility with the former prediction adapter has no bearing on this calculation.

## Python API

`run(report: str, ddof: int = 1) -> dict` accepts inline text and returns the aggregate result. It opens no paths or URLs. `call` takes the same arguments and returns `ok`, `tool` and either `result` or `error`. See [api.py](api.py) and [schema.json](schema.json).

## Input parameters

| Name | Type | Required | Default | Meaning and validation |
|---|---|---|---|---|
| `report` | str | yes | — | Comma-separated text up to 1,000,000 characters, with a unique header and at least one nonblank data row. |
| `ddof` | int | no | 1 | Divisor adjustment. Use 1 for sample standard deviation or 0 for population standard deviation. |

Read the file as UTF-8. A leading byte order mark is accepted. Each row must match the header width. The required `measured_melting_temperature_c` field accepts finite numbers from −273.15 to 1,000,000 °C. The upper bound follows the project CSV reader's numeric limit. It has no biological interpretation. Empty fields, `NA` and `N/A` count as missing after trimming spaces. A blank line is ignored.

The reader recognizes `unit` and `units` regardless of capitalization or surrounding whitespace. It rejects multiple unit columns. When one is present, every row must say `degC`, `C` or `°C`. Another measured melting-temperature column makes the units ambiguous and the reader rejects the file. Values in prediction and optimum-temperature columns are ignored.

## Output parameters

| Field | Type | Meaning |
|---|---|---|
| `operation`, `inference_executed` | str, bool | Always `measurement_quality` and `false`. |
| `unit` | str | Always `degC`. |
| `records`, `measurements`, `missing` | int | Data rows, present observations and absent observations. |
| `missing_fraction` | float | Missing rows divided by data rows, from 0 to 1. |
| `distinct_measurements` | int | Number of distinct present numeric values, with no rounding. |
| `mean_c` | float or null | Arithmetic mean of present observations in °C, or null if none are present. |
| `ddof`, `stdev_c` | int, float or null | Divisor adjustment and standard deviation in °C. The divisor is the observation count minus `ddof`. |
| `missing_reason` | str or null | Explains an absent mean or deviation. A nonpositive divisor leaves the deviation undefined. |

## Usage examples

The [benchmark CSV](examples/benchmark.csv) is the project's two-row Seq2Topt arithmetic fixture. Its two measured Tm entries are both 50 °C. The numbers are illustrative and carry no experimental claim. [example.py](example.py) reads the entire file into the same `report` field used by the [JSON request](examples/request.json).

```python
import math
from api import run
from example import request

result = run(**request)
assert result["operation"] == "predict" and result["inference_executed"] is True
assert result["device"] in ("cpu", "cuda")
assert result["unit"] == "degC" and math.isfinite(result["predicted_tm_c"])
```

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

## Advanced options

For measurements 10 °C and 20 °C, `ddof=0` gives 5 °C and `ddof=1` gives the square root of 50 in °C. The [tests](test_api.py) exercise both choices, missing data, unit conflicts and malformed rows.

## Hardware requirements

CPU only. Memory grows with the supplied report. No GPU or remote service is required.

## Limitations

This is a measurement-only quality check. The separate Seq2Topt benchmark reader compares estimates with observations. This API does not evaluate prediction accuracy, confirm experimental provenance or implement the legacy modeling operation.

## Troubleshooting

If a report only contains `melting_temperature_c`, it lacks the required measured column. Check the original source and its units. An estimate cannot supply a missing observation. With a single observation the sample standard deviation is null.

## License

No prediction code, model weights or original dataset is included. The cited Seq2Topt repository contains the GNU GPL version 3. Its model and underlying data have separate, unverified terms. See the [license record](license.yaml).

## References

- [Seq2Topt project documentation](https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/README.md) identifies the Tm endpoint and Celsius units.
- [Qiu et al., Briefings in Bioinformatics, 2025](https://doi.org/10.1093/bib/bbaf114) describes the original project.
- [Python statistics](https://docs.python.org/3/library/statistics.html) · [Source notes](links.yaml) · [Citations](cite.bib)

## Sources, License, and Citation

### Sources

```yaml
legacy_operation: seq2tm
legacy_version: official-v1.0.0-adapter-1
legacy_entry_type: dispatcher
legacy_handler: zymeforge.harness.tools:seq2tm_predict
entrypoint_sha256: 7f4ad2b3207e890f01b45ca200c651a150b368e61b2c2aa4b64b7671cc4baed2
scope: Aggregate file quality for the project's measured_melting_temperature_c column only.
fixture: Project Seq2Topt example benchmark.csv, copied without changes.
references:
- https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/README.md
- https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/LICENSE
- https://doi.org/10.1093/bib/bbaf114
- https://docs.python.org/3/library/statistics.html
- https://docs.python.org/3/library/csv.html
```

### License

```yaml
implementation: Independent standard-library CSV reader. No original model code bundled.
upstream_software: The referenced Seq2Topt repository includes GNU GPL version 3.
upstream_license: https://github.com/SizheQiu/Seq2Topt/blob/47536787aebbe52dc3361612d83cc0bde3aaa9d9/LICENSE
dependency: https://docs.python.org/3/license.html
legacy_dispatcher: No dispatcher code bundled. License not independently verified.
weights: No weights bundled. Original terms unverified.
data: Project arithmetic fixture only. No third-party experimental dataset included.
```

### Citation

```bibtex
@article{qiu2025seq2topt,
  author = {Qiu, S. and Hu, B. and Zhao, J. and Xu, W. and Yang, A.},
  title = {{Seq2Topt}: A Sequence-Based Deep Learning Predictor of Enzyme Optimal Temperature},
  journal = {Briefings in Bioinformatics},
  volume = {26},
  number = {2},
  year = {2025},
  doi = {10.1093/bib/bbaf114}
}

@misc{seq2tm_measurement_quality,
  title = {{enzyme-tools} measurement quality reader for {Seq2Tm} records},
  note = {Independent arithmetic on archived Celsius measurements. No prediction model is executed.}
}
```
