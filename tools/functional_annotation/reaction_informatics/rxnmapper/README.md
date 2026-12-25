# RXNMapper

![RXNMapper Banner](assets/banner.jpg)

**RXNMapper** is an unsupervised deep-learning tool for automated atom-to-atom mapping of chemical reactions directly from unmapped reaction SMILES strings.

Built on an ALBERT Transformer language model trained on reaction SMILES without manually labeled atom-mapping data, RXNMapper extracts atom correspondences directly from learned self-attention weights and computes a mapping confidence score for each reaction.

In enzyme discovery and engineering, RXNMapper prepares atom-mapped reaction inputs required by mechanistic and enzyme-retrieval models (such as ClipZyme and SelenzymeRF) and helps pinpoint reactive bond-forming and bond-breaking centers.

**In ZymeKit:** This wrapper runs the local RXNMapper ALBERT model on CPU or CUDA for one supplied reaction SMILES (`A>>B`) and returns `mapped_rxn`, `confidence`, and the resolved execution `device`.

## Installation & Model Weights

In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged.

On Linux x86-64, run [install.sh](install.sh) from this directory to check an existing installation. `PYTHON_BIN` selects a specific interpreter. The default check hides CUDA and tests CPU execution without downloads.

```bash
./install.sh --check
./install.sh --check --device cuda
```

Run the CUDA check only with an assigned GPU and a CUDA build of PyTorch. For an isolated Conda installation, configure `HTTPS_PROXY` for downloads and choose one command.

```bash
TOOL_PREFIX="$HOME/.conda/envs/enzyme-rxnmapper" ./install.sh --device cpu
TOOL_PREFIX="$HOME/.conda/envs/enzyme-rxnmapper-cuda" ./install.sh --device cuda
```

With no explicit prefix the installer first checks for an existing SDK in the active Python environment. It leaves existing environments unchanged. For a new prefix it creates Python 3.11, selects the PyTorch 2.11.0 CPU or CUDA 12.8 wheel, installs [the dependencies](requirements.txt), runs `pip check` and tests the actual mapping. Activate the chosen prefix before running the examples. Verification covered existing installations. The fresh CUDA recipe remains untested.

### Model Weights & Assets

RXNMapper 0.4.3 supplies the `albert_heads_8_uspto_all_1310k` checkpoint and vocabulary under its own package. Loading uses the installed directory and requires no external service. The tested installation used Python 3.11.17, PyTorch 2.11.0+cu128, Transformers 4.57.6, RDKit 2026.9.1, rxn-chem-utils 1.6.0 and NumPy 1.26.4.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rxnmapper --example
python zymekit.py run rxnmapper --file tools/functional_annotation/reaction_informatics/rxnmapper/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/rxnmapper
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `reaction` | `string` | Yes | `—` | Reaction SMILES, A>>B |
| `device` | `string` | No | `'cpu'` | Model execution device. Explicit cuda requires a visible CUDA device. Auto selects CUDA when available and CPU otherwise. |

| Output Field | Type | Description |
|---|---|---|
| `mapped_rxn` | `string` | Mapped rxn |
| `confidence` | `number` | Confidence |
| `device` | `string` | Actual device type of the model parameters during execution. |

## Limitations & Troubleshooting

**Hardware:** CPU execution requires no accelerator. CUDA execution requires a compatible NVIDIA driver and PyTorch wheel. An NVIDIA A100 passed the example with the same mapped reaction as the CPU. Peak memory for other inputs remains unmeasured.

The API accepts one reaction at a time. It rejects whitespace, separate agent fields and pipe annotations. Model confidence does not establish experimental validity. In the tested example the CPU and CUDA confidence values differed by less than 0.000000003.

**Troubleshooting:**

An explicit CUDA request fails if PyTorch cannot access a GPU. Check the selected environment with `./install.sh --check --device cuda`. Automatic mode selects CPU if CUDA is unavailable. If loading fails, verify that the wheel includes the default checkpoint and that `pkg_resources` remains available. See [schema.json](schema.json) and the [SDK comparison tests](test_api.py).

## Sources & Citation

**Source**:
- https://github.com/rxn4chemistry/rxnmapper
- https://doi.org/10.1126/sciadv.abe4166

**Citation**:
```bibtex
@article{schwaller2021extraction,
  author = {Schwaller, Philippe and Hoover, Benjamin and Reymond, Jean-Louis and Strobelt, Hendrik and Laino, Teodoro},
  title = {Extraction of organic chemistry grammar from unsupervised learning of chemical reactions},
  journal = {Science Advances},
  year = {2021},
  volume = {7},
  number = {15},
  pages = {eabe4166},
  doi = {10.1126/sciadv.abe4166}
}
```
