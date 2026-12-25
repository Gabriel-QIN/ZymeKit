# DeepTMHMM

![DeepTMHMM Banner](assets/banner.jpg)

**DeepTMHMM** (version 1.0) is a deep-learning method for predicting the membrane topology of both alpha-helical and beta-barrel transmembrane proteins directly from amino-acid sequence, while also distinguishing signal peptides and globular soluble proteins. By combining protein language model representations with structured sequence decoding, it accurately assigns per-residue localization across membrane classes.

DeepTMHMM feeds per-residue embeddings $\mathbf{E}$ from the pretrained ESM-1b protein language model into an ensemble of five recurrent neural network folds that score each amino acid across membrane, loop, periplasmic, and signal-peptide states. Each fold $m \in \{1, \dots, 5\}$ decodes a biologically valid state sequence $\mathbf{y}^*$ with a linear-chain conditional random field (CRF), and consensus selects the fold with highest topology agreement (breaking ties by CRF log-likelihood):

$$
\mathbf{y}^* = \arg\max_{\mathbf{y}} \log P(\mathbf{y} \mid \mathbf{E};\, \boldsymbol{\theta}_m)
$$

In enzyme discovery and engineering, DeepTMHMM is used to separate soluble enzymes from alpha-helical or beta-barrel membrane proteins, define signal-peptide and loop boundaries for truncation or tagging, and determine whether active-site residues face the cytosolic, periplasmic, or extracellular compartment.

**In ZymeKit:** This wrapper runs local single-record DeepTMHMM 1.0 Academic inference on one protein FASTA input (`fasta`, optional `device`) using a licensed local release, returning per-residue topology labels (`inside`, `outside`, `TMhelix`, `TMbeta`, `signal`, and `periplasm`).

## Installation & Model Weights

Obtain and unpack the academic release separately. From the toolkit directory on Linux x86-64, use a dedicated environment.

```bash
conda create -y -n deeptmhmm python=3.11 pip
conda activate deeptmhmm
export DEEPTMHMM_DATA=/path/to/DeepTMHMM-Academic-License-v1.0
bash install.sh
bash install.sh --check
```

For an existing installation, activate it and run only the check. For mainline MCP, set the private `local.json` profile's `python` to that interpreter and `assets` to the extracted directory. Use absolute paths and run the catalog and MCP checks for this key.

Keep the original Python modules, five fold archives and three ESM files together. The adapter checks [fold digests](folds.sha256) before loading old PyTorch archives. Only use trusted publisher files. [Dependencies](requirements.txt) target the tested Python 3.11 environment.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run deeptmhmm --example
python zymekit.py run deeptmhmm --file tools/enzyme_properties/localization_and_topology/deeptmhmm/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/localization_and_topology/deeptmhmm
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `fasta` | `string` | Yes | — |  |
| `device` | `cpu` \| `cuda` \| `auto` | No | `"cpu"` |  |

| Output Field | Type | Description |
|---|---|---|
| `model` | `any` |  |
| `device` | `any` |  |
| `length` | `integer` |  |
| `category` | `any` |  |
| `topology` | `string` |  |
| `inference_executed` | `any` |  |

## Limitations & Troubleshooting

**Hardware requirements**

CPU or a CUDA-compatible GPU with sufficient memory for ESM-1b and all five folds. A temporary directory holds the embedding during each call.

Single-record topology only. No batch submissions, probability exports or hosted fallback.

Check the extracted directory and run the installer with `--check`. Legacy PyTorch source warnings can occur with this release. A digest mismatch stops loading. If system cuDNN conflicts with the PyTorch wheel, run the isolated interpreter with LD_LIBRARY_PATH unset. For MCP use the per-tool cuda_python launcher to keep this change local.

## Sources & Citation

**Source**:
- https://services.healthtech.dtu.dk/services/DeepTMHMM-1.0/
- https://dtu.biolib.com/DeepTMHMM
- https://doi.org/10.1101/2022.04.08.487609

**License**: DTU terms for hosted and local use

**Citation**:
```bibtex
@misc{deeptmhmm,
  title = {{DeepTMHMM}: Deep learning predicts topology of alpha and beta transmembrane proteins},
  howpublished = {\url{https://dtu.biolib.com/DeepTMHMM}},
  doi = {10.1101/2022.04.08.487609}
}
```
