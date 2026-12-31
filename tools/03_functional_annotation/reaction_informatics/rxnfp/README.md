# RXNFP

![RXNFP Banner](assets/banner.jpg)

**RXNFP** (Reaction Fingerprints) is a Transformer-based neural representation framework that encodes chemical reaction SMILES into continuous dense embeddings and reaction class predictions.

Trained on chemical reaction SMILES using BERT language modeling (`bert_ft`), RXNFP maps transformations into 256-dimensional continuous embedding vectors that capture chemical and mechanistic relationships, and provides a fine-tuned 50-class reaction classifier (`bert_ft_10k_25s`).

In enzyme discovery and engineering, RXNFP supports continuous reaction-space mapping, nearest-neighbor reaction similarity search, and dense reaction featurization for modeling enzyme–reaction compatibility.

**In ZymeKit:** This wrapper runs the local RXNFP SDK on CPU or CUDA for one supplied reaction SMILES (`A>>B`) to compute a 256-element fingerprint (`task="fingerprint"`, default) or return top-k ranked numeric class IDs and softmax scores across 50 outputs (`task="classify"`).

## Installation & Model Weights

In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged.

On Linux x86-64, use [install.sh](install.sh) to test an existing environment. `--check` performs no downloads and defaults to a CPU test with CUDA hidden.

```bash
./install.sh --check
./install.sh --check --device cuda
```

Run the second command only with an assigned CUDA device and a CUDA build of PyTorch. Set `PYTHON_BIN` to test a specific interpreter. To request a dedicated Conda prefix, configure `HTTPS_PROXY` for downloads and choose one of these commands.

```bash
TOOL_PREFIX="$HOME/.conda/envs/enzyme-rxnfp" ./install.sh --device cpu
TOOL_PREFIX="$HOME/.conda/envs/enzyme-rxnfp-cuda" ./install.sh --device cuda
```

The installer first tries the active interpreter when no prefix was requested. For a new prefix, it creates Python 3.8, selects the PyTorch 2.2.2 CPU or CUDA 12.1 wheel, installs [the dependencies](requirements.txt), runs `pip check` and tests both checkpoints. Activate the chosen prefix before running the examples. The CUDA installation recipe has not been tested from a fresh prefix.

### Model Weights & Assets

Keep both directories under `rxnfp/models/transformers/` in the installed distribution. The API does not download models and uses no server. RXNFP imports `pkg_resources`, so the dedicated environment retains a compatible setuptools version.

The classifier verifies the configuration, vocabulary and weight hashes in [api.py](api.py) before loading. The expected SHA-256 of its `pytorch_model.bin` is `f9bcac41c7c09eb0ca2c0b355494fe92ca03aa5085e0f2b7a44f716212e61c71`. The bundled config has two placeholder labels even though the trained head has 50 rows. The loader removes those placeholder mappings, uses the declared 50 labels and strictly loads all learned tensors. No training data is required.

Both models passed in the existing CPU environment with Python 3.8.20, PyTorch 2.2.2+cpu, Transformers 4.30.2 and RDKit 2023.9.6. The CUDA test reused the RXNFP package and weights with Python 3.11.17, PyTorch 2.11.0+cu128, Transformers 4.57.6 and RDKit 2026.9.1. The full historical RXNFP dependency set targets older Python and SciPy versions.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rxnfp --example
python zymekit.py run rxnfp --file tools/functional_annotation/reaction_informatics/rxnfp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/rxnfp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `reaction` | `string` | Yes | `—` | Reaction SMILES, A>>B |
| `task` | `string` | No | `'fingerprint'` | Select the bert_ft fingerprint or the trained bert_ft_10k_25s classification model. |
| `top_k` | `integer | null` | No | `None` | Number of highest-scoring classes to return. Null selects three for classification and is unused for fingerprinting. |
| `device` | `string` | No | `'cpu'` | Model execution device. Explicit cuda requires a visible CUDA device. Auto selects CUDA when available and CPU otherwise. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | RXNFP checkpoint name. |
| `device` | `string` | Actual device type of the model parameters during execution. |

## Limitations & Troubleshooting

**Hardware:** CPU execution is the default. CUDA execution requires an NVIDIA driver compatible with the installed PyTorch wheel. The example passed on an NVIDIA A100. Peak memory for other inputs is unmeasured.

The API requires both sides of one reaction. It rejects whitespace, a separate agent field and pipe annotations. Classification rejects unknown tokens and inputs that would lose characters or need truncation. The output indices have no verified chemical name or EC assignment here. Scores describe relative model preference within the 50 classes. They cannot establish feasibility, yield or experimental success. Floating-point results can differ slightly between runtimes.

**Troubleshooting:**

An explicit CUDA request raises an error if PyTorch cannot use CUDA. Check the assigned device and wheel with `./install.sh --check --device cuda`. Only `auto` selects CPU when CUDA is unavailable. For a model hash mismatch, restore the original RXNFP 0.1.0 package. The [SDK comparison tests](test_api.py) compare every class score with a separate Transformers load and the default vector with the fingerprint SDK. See also the [schema](schema.json).

## Sources & Citation

**Source**:
- https://github.com/rxn4chemistry/rxnfp
- https://pypi.org/project/rxnfp/

**Citation**:
```bibtex
@article{schwaller2021mapping,
  title = {Mapping the space of chemical reactions using attention-based neural networks},
  author = {Schwaller, Philippe and Probst, Daniel and Vaucher, Alain C. and Nair, Vishnu H. and Kreutter, David and Laino, Teodoro and Reymond, Jean-Louis},
  journal = {Nature Machine Intelligence},
  volume = {3},
  number = {2},
  pages = {144--152},
  year = {2021}
}
```
