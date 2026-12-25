# DISCODE

![DISCODE Banner](assets/banner.jpg)

**DISCODE** (Deep learning-based Iterative pipeline to analyze Specificity of COfactors and to Design Enzyme) is a sequence-based deep-learning classifier for predicting NAD and NADP cofactor binding specificity in enzymes.

DISCODE extracts final-layer per-residue hidden states from an ESM-2 35M protein language model encoder (excluding start and end tokens) and passes them through a trained Transformer classification head with two independent sigmoid outputs evaluated at a 0.5 probability threshold for NAD and NADP binding.

In enzyme discovery and engineering, DISCODE rapidly annotates candidate oxidoreductases for putative NAD or NADP preference during enzyme discovery, library triage, and cofactor-specificity switching studies.

**In ZymeKit:** This wrapper runs the local DISCODE 1.0.1 classifier on CPU or CUDA for a single standard amino acid sequence (1–1,022 residues) and returns the two independent whole-record binary decisions (`nad_positive`, `nadp_positive`), sequence length, resolved device, and evidence metadata.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run discode --example
python zymekit.py run discode --file tools/functional_annotation/cofactor_prediction_and_annotation/discode/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/cofactor_prediction_and_annotation/discode
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

Whole-record classification only. No probabilities, saliency maps, residue rankings, mutation scans or design operations are exposed. The smoke test checks agreement with the original classifier on one input. It does not establish scientific accuracy.

**Troubleshooting:**

The adapter loads only the reviewed `discode/models.py` from the installed distribution. It checks the source digest before import to avoid loading unrelated plotting modules. If that check fails, verify the 1.0.1 distribution and review any original changes.

## Sources & Citation

**Source**:
- https://github.com/SBML-Kimlab/DISCODE
- https://doi.org/10.1016/j.ymben.2024.11.007

**License**: MIT

**Citation**:
```bibtex
@article{kim2025discode,
  author = {Kim, J. and Woo, J. and Park, J. Y. and Kim, K. J. and Kim, D.},
  title = {Deep learning for {NAD}/{NADP} cofactor prediction and engineering using transformer attention analysis in enzymes},
  journal = {Metabolic Engineering},
  year = {2025},
  volume = {87},
  pages = {86--94},
  doi = {10.1016/j.ymben.2024.11.007}
}
```
