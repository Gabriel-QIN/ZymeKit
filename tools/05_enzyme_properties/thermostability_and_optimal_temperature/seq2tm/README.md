# Seq2Tm

![Seq2Tm Banner](assets/banner.jpg)

**Seq2Tm** is a lightweight, sequence-based deep-learning predictor from the Seq2Topt suite that estimates protein melting temperature ($T_m$, in °C) directly from a single amino-acid sequence. Because melting temperature provides a direct quantitative readout of thermal unfolding stability, it enables rapid thermostability screening without 3D structures or multiple sequence alignments.

Seq2Tm extracts compact 320-dimensional residue embeddings from the 8M-parameter ESM-2 protein language model (`esm2_t6_8M_UR50D`) and processes them with a multi-head attention and residual dense regression network (`MultiAttModel`). By aggregating local sequence motifs weighted by multi-head attention, the network predicts a continuous $T_m$ value in degrees Celsius on either CPU or CUDA.

In enzyme discovery and engineering, Seq2Tm is used to pre-screen enzyme homologs from metagenomic mining, prioritize thermostable variants in directed-evolution libraries prior to DSF or DSC characterization, and complement catalytic optimum temperature ($T_{\mathrm{opt}}$) predictions from Seq2Topt.

**In ZymeKit:** This wrapper runs standalone pretrained Seq2Tm inference (`operation="predict"`) on a single protein sequence to predict melting temperature ($T_m$, °C) on CPU or CUDA. It also provides zero-dependency measurement-quality auditing of archived Celsius benchmark CSV tables (`operation="inspect_report"`).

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

## Sources & Citation

**Source**:
- https://github.com/SizheQiu/Seq2Topt
- https://doi.org/10.1093/bib/bbaf114

**Citation**:
```bibtex
@article{qiu2025seq2topt,
  author = {Qiu, S. and Hu, B. and Zhao, J. and Xu, W. and Yang, A.},
  title = {{Seq2Topt}: A Sequence-Based Deep Learning Predictor of Enzyme Optimal Temperature},
  journal = {Briefings in Bioinformatics},
  volume = {26},
  number = {2},
  year = {2025},
  doi = {10.1093/bib/bbaf114},
  url = {https://doi.org/10.1093/bib/bbaf114}
}
```
