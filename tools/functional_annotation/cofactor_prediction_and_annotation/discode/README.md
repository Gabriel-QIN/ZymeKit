# DISCODE cofactor classification

Classify a supplied protein record with the local DISCODE cofactor classifier. Return only the two independent NAD and NADP decisions. Upstream repository: <https://github.com/SBML-Kimlab/DISCODE/blob/af7884d2681549946786b9a4f2bc30de5e1bcabf/LICENSE>.

![DISCODE cofactor classification overview](upstream/DISCODE.png)

## What It Does

Read one supplied sequence and return two independent whole-record decisions for NAD and NADP using the local DISCODE classifier.

**Scientific use cases:**

Annotate an existing oxidoreductase record within the scope of the original cofactor model. The two labels are model predictions. Neither is experimental evidence.

- **Inputs:** `sequence`, `device`.

- **Outputs:** `length`, `device`, `nad_positive`, `nadp_positive`, `evidence`.

## How It Works

The ESM-2 35M encoder supplies final-layer residue states, excluding the start and end tokens. The installed DISCODE 1.0.1 classifier applies its trained transformer and independent sigmoid outputs. Each decision uses the upstream threshold of 0.5.

DISCODE classifies NAD/NADP cofactor binding directly from amino acid sequence using a fine-tuned pretrained protein language model backbone.

## Installation & Model Weights

In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged.

Use an existing Python 3.11 environment containing the official DISCODE 1.0.1 package, fair-esm 2.0.0 and PyTorch 2.11.0. From this directory, point to the local model root.

```bash
export DISCODE_DATA="/path/to/models"
PYTHON_BIN=python bash install.sh --check
python example.py
```

For a new prefix set `DISCODE_SOURCE` to an authorized local checkout of the official 1.0.1 source, set HTTPS_PROXY for downloads and run `bash install.sh`. Activate `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-discode`. The script installs the classifier dependencies from [requirements.txt](requirements.txt). Plotting and notebook dependencies are not required.

The optional `python source.py check` compares the project metadata, README, figure and license with the [source lock](source.lock.json). `DISCODE_SOURCE_DIR` selects an existing checkout for that check. The default is `upstream/`. This check does not authenticate the installed model or import the classifier.

### Model Weights & Assets

Place or locally link the following files under `DISCODE_DATA`, which defaults to `data/` next to the adapter. The process caches one encoder and classifier pair by resolved directory and device. Changing either replaces the cached pair. Restart the process after replacing weights in place. The adapter reads only local files.

| Relative file | Verified SHA-256 |
|---|---|
| sources/SBML-Kimlab--DISCODE/weights/weights.pt | `1d62beb96521a3bb9d9650dcbc808b51af1cf8a27db2de26bbf02d5d2b323971` |
| DISCODE/torch/hub/checkpoints/esm2_t12_35M_UR50D.pt | `7f21e80e61d16a71735163ef555d3009afb0c98da74c48e29df08606973cc55e` |
| DISCODE/torch/hub/checkpoints/esm2_t12_35M_UR50D-contact-regression.pt | `16641e05d830d0ce863dd152dbb8c2f3ddfa3c3ec2a66080152c8abad01d8585` |

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("discode", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run discode --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/cofactor_prediction_and_annotation/discode
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | `—` |  |
| `device` | `string` | No | `'cpu'` | Device for both the encoder and the classifier. Auto selects visible CUDA when available. |

| Output Field | Type | Description |
|---|---|---|
| `length` | `integer` |  |
| `device` | `string` | Actual device of the DISCODE classifier output. |
| `nad_positive` | `boolean` |  |
| `nadp_positive` | `boolean` |  |
| `evidence` | `any` |  |

## Limitations & Troubleshooting

**Hardware:** The single alphabet record returned identical labels on Linux x86-64 CPU and an NVIDIA A100 80 GB PCIe with PyTorch 2.11.0 and CUDA 12.8. CPU execution needs no GPU. Peak memory is unknown.

To repeat the [device check](test_api.py), run `python -c "from test_api import test_device; test_device()"` from this directory. With CUDA visible it compares both labels on the two devices. With CUDA hidden it checks automatic CPU selection and explicit CUDA rejection.

Whole-record classification only. No probabilities, saliency maps, residue rankings, mutation scans or design operations are exposed. The smoke test checks agreement with the upstream classifier on one input. It does not establish scientific accuracy.

**Troubleshooting:**

The adapter loads only the reviewed `discode/models.py` from the installed distribution. It checks the source digest before import to avoid loading unrelated plotting modules. If that check fails, verify the 1.0.1 distribution and review any upstream changes.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/SBML-Kimlab/DISCODE
- https://github.com/facebookresearch/esm
- https://github.com/SBML-Kimlab/DISCODE/blob/af7884d2681549946786b9a4f2bc30de5e1bcabf/LICENSE
- https://github.com/SBML-Kimlab/DISCODE/blob/af7884d2681549946786b9a4f2bc30de5e1bcabf/pyproject.toml
upstream_images:
  project: https://github.com/SBML-Kimlab/DISCODE/blob/af7884d2681549946786b9a4f2bc30de5e1bcabf/DISCODE.png
```

### License

```yaml
data: unverified
redistribution: Preserve the software copyright and MIT permission notice. Review model files, third-party components and data separately.
reference: https://github.com/SBML-Kimlab/DISCODE/blob/af7884d2681549946786b9a4f2bc30de5e1bcabf/LICENSE
software: MIT for the reviewed 1.0.1 source
weights: unverified
```

### Citation

```bibtex
@misc{discode,
  title = {DISCODE},
  howpublished = {\url{https://github.com/SBML-Kimlab/DISCODE}}
}
```
