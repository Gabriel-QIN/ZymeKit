# ProteInfer

![ProteInfer Banner](assets/banner.jpg)

**ProteInfer** is a deep-learning framework that uses dilated convolutional neural networks to predict protein functional properties directly from unaligned amino acid sequences.

Trained on curated sequence-function datasets, ProteInfer infers Enzyme Commission (EC) numbers, Gene Ontology (GO) terms, and Pfam domain labels at high throughput while generating per-residue attribution maps that highlight sequence motifs driving each prediction.

In enzyme discovery and engineering, ProteInfer enables rapid proteome-scale functional annotation and cross-validation of sequence-derived EC and GO assignments alongside homology-based methods.

**In ZymeKit:** This wrapper performs read-only inspection of an existing tab-separated ProteInfer export (`report`, with optional `strict_namespace`), tallying predicted labels by ontology namespace and description coverage (`inference_executed: false`) without running model inference.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run proteinfer --example
python zymekit.py run proteinfer --file tools/functional_annotation/function_and_ec_prediction/proteinfer/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/function_and_ec_prediction/proteinfer
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
- https://doi.org/10.7554/eLife.80942

**Citation**:
```bibtex
@article{sanderson2023proteinfer,
  author = {Sanderson, Theo and Bileschi, Maxwell L. and Belanger, David and Colwell, Lucy J.},
  title = {{ProteInfer}, deep neural networks for protein functional inference},
  journal = {eLife},
  year = {2023},
  volume = {12},
  pages = {e80942},
  doi = {10.7554/eLife.80942}
}
```
