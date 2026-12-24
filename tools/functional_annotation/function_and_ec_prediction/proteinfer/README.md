# ProteInfer file inspection

![proteinfer Banner](assets/banner.jpg)

**ProteInfer** is a deep learning framework that uses dilated convolutional neural networks to predict protein functional properties directly from unaligned amino acid sequences. Capable of accurately inferring Enzyme Commission (EC) numbers and Gene Ontology (GO) terms at high speed, it also provides per-residue attribution maps that highlight the specific sequence regions driving each functional prediction.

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

## Sources & Citation

**Source**:
- https://github.com/google-research/proteinfer

**Citation**:
```bibtex
@misc{proteinfer,
  title = {ProteInfer},
  howpublished = {\url{https://github.com/google-research/proteinfer}}
}
```
