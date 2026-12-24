# RXNMapper

Map atoms in one supplied reaction SMILES with RXNMapper. Report the actual ALBERT device. Original repository: <https://github.com/rxn4chemistry/rxnmapper>.

## What It Does

RXNMapper is an unsupervised Transformer-based atom-mapping tool trained with masked reaction language modeling to identify which reactant atoms become which product atoms across a chemical reaction. Accurate atom-to-atom mapping is essential for detecting bond-change centers, tracking metabolic pathways, and computing reacting-fragment similarities for enzyme discovery.

This toolkit runs the local ALBERT-based RXNMapper 0.4.3 model on a single reaction SMILES and returns the atom-mapped reaction string, mapping confidence score, and execution device offline.

**Scientific use cases:**

Annotate atom correspondence in small-molecule or enzymatic reactions, identify reactive centers prior to downstream enzyme retrieval, or attach reproducible atom-map labels to reaction records. Symmetric molecules may admit multiple chemically equivalent valid mappings.

- **Inputs:** `reaction`, `device`.

- **Outputs:** `mapped_rxn`, `confidence`, `device`.

## How It Works

RXNMapper extracts atom-to-atom correspondences from the self-attention weights of its packaged ALBERT checkpoint. Given attention weights $A_{ij}$ between reactant atom token $i$ and product atom token $j$, each product atom selects the highest-weighted reactant correspondence and scores overall mapping confidence as the product of peak attentions:

$$\pi(j) = \arg\max_i A_{ij}, \quad C = \prod_{j \in \mathcal{P}} \max_i A_{ij}$$

Version 0.4.3 selects CUDA automatically inside its constructor, so this adapter selects the requested device before loading weights while keeping the SDK's default checkpoint, head, layer, and multiplier.

Official repository: https://github.com/rxn4chemistry/rxnmapper

RXNMapper extracts atom-to-atom mappings from the self-attention weights of a Transformer trained with masked reaction language modeling.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("rxnmapper", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run rxnmapper --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/rxnmapper
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/rxn4chemistry/rxnmapper
```

### License

```yaml
data: unverified
installed_distributions:
  numpy:
    license: See distribution license
    version: 1.26.4
  pandas:
    license: See distribution license
    version: 2.3.3
  rdkit:
    license: BSD-3-Clause
    version: 2026.9.1
  rxn-chem-utils:
    license: MIT
    version: 1.6.0
  rxnmapper:
    license: MIT
    version: 0.4.3
  scipy:
    license: See distribution license
    version: 1.13.1
  setuptools:
    license: MIT
    version: 81.0.0
  tokenizers:
    license: Apache Software License
    version: 0.22.2
  torch:
    license: BSD-3-Clause
    version: 2.11.0+cu128
  transformers:
    license: Apache 2.0 License
    version: 4.57.6
redistribution: Review original terms before distributing.
reference: https://github.com/rxn4chemistry/rxnmapper
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{rxnmapper,
  title = {RXNMapper},
  howpublished = {\url{https://github.com/rxn4chemistry/rxnmapper}}
}
```
