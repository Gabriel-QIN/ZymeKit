# ProteInfer file inspection

Tally annotation types in an existing ProteInfer export. File inspection only. No model inference. Original repository: <https://github.com/google-research/proteinfer>.

## What It Does

ProteInfer is a deep dilated convolutional neural network trained to predict Gene Ontology (GO) terms, Enzyme Commission (EC) numbers, and Pfam family labels directly from unaligned amino acid sequences. Its exported tab-separated tables capture per-sequence predictions alongside confidence scores and human-readable descriptions.

This toolkit parses and tallies annotation namespaces in an existing ProteInfer TSV export. Only the report reader is integrated; no model inference is executed.

**Scientific use cases:**

Audit exported ProteInfer prediction files before importing them into downstream reports or pipelines, quantifying how many predictions fall under GO, EC, or Pfam namespaces and how many rows carry nonempty descriptions.

- **Inputs:** `report`, `strict_namespace`.

- **Outputs:** `operation`, `inference_executed`, `sequences`, `by_namespace`, `described`.

## How It Works

The reader follows the tab-separated export schema defined by `proteinfer.py` (`sequence_name`, `predicted_label`, `confidence`, and `description`). It classifies recognized GO, EC, and Pfam label prefixes into `by_namespace`, counts unique sequences, and tallies nonempty description cells while recording `inference_executed: false`.

## Installation & Model Weights

Run `./install.sh --check` to verify the reader with Python 3.10 or newer. The check uses `$TOOL_PREFIX/bin/python` if set, then `PYTHON_BIN` or `python3` if no prefix was selected. Relative prefixes resolve from the calling directory. To create a dedicated Conda prefix on Linux, configure HTTPS_PROXY and run the following.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-proteinfer-reader"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

The file reader uses only the Python standard library. It installs no model or checkpoints.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("proteinfer", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run proteinfer --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/function_and_ec_prediction/proteinfer
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `report` | `string` | Yes | `—` | A tab-separated export with sequence_name, predicted_label, confidence and description columns. |
| `strict_namespace` | `boolean` | No | `False` | Reject unknown label prefixes instead of collecting them in the other group. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Inspect an existing ProteInfer annotation TSV. |
| `inference_executed` | `boolean` | This result describes the supplied file only. |
| `sequences` | `integer` |  |
| `by_namespace` | `object` |  |
| `described` | `integer` |  |

## Limitations & Troubleshooting

**Hardware:** CPU only. Memory scales with the input size.

The input is an existing file supplied as text. The original prediction model is outside this operation. No functional prediction can be inferred from a successful file check.

**Troubleshooting:**

Compare line breaks, column delimiters and identifiers with the [schema](schema.json). Use the original text export to avoid spreadsheet conversions.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/google-research/proteinfer
```

### License

```yaml
data: Use authorized files only
reference: https://github.com/google-research/proteinfer
scope: Independent file reader
upstream_software: Apache-2.0
weights: Not used or distributed
```

### Citation

```bibtex
@misc{proteinfer,
  title = {ProteInfer},
  howpublished = {\url{https://github.com/google-research/proteinfer}}
}
```
