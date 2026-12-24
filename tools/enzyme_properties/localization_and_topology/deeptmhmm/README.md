# DeepTMHMM 1.0 Academic

## What It Does

**DeepTMHMM 1.0** is a widely used deep-learning method for predicting the membrane topology of both alpha-helical and beta-barrel transmembrane proteins directly from sequence, while also distinguishing signal peptides and globular soluble proteins. By combining a pretrained protein language model with structured sequence decoding, it achieves high accuracy across membrane protein classes and helps researchers annotate enzyme localization, domain orientation, and construct boundaries before biochemical or structural studies.

**Supported operations in ZymeKit:**
- Predicts per-residue membrane topology annotations (`inside`, `outside`, `TMhelix`, `TMbeta`, `signal`, and `periplasm`) for a single protein sequence using the locally licensed academic release (`deeptmhmm`).

**Scientific use cases:**
- Distinguishing soluble enzymes from alpha-helical or beta-barrel membrane proteins.
- Annotating signal peptides and cytoplasmic/extracellular loop boundaries for truncation or tagging designs.
- Checking whether predicted active-site residues face the cytosolic, periplasmic, or extracellular compartment.

## How It Works

DeepTMHMM feeds per-residue representations from the pretrained ESM-1b protein language model into an ensemble of five recurrent neural network folds that score each amino acid across membrane, loop, and signal-peptide states. Each fold decodes a globally consistent topology path using a linear-chain conditional random field (CRF) to enforce biologically valid state transitions. Finally, consensus selects the fold with the highest topology agreement across the ensemble, breaking ties by CRF log-likelihood.

For each fold $m \in \{1, \dots, 5\}$, a linear-chain CRF decodes the most probable per-residue topology sequence $\mathbf{y}^*$ maximizing the conditional log-likelihood:

$$
\mathbf{y}^* = \arg\max_{\mathbf{y}} \log P(\mathbf{y} \mid \mathbf{E};\, \boldsymbol{\theta}_m)
$$

Consensus selects the fold with the highest topology agreement count, breaking ties by CRF log-likelihood.

**Original repository:** [https://services.healthtech.dtu.dk/services/DeepTMHMM-1.0/](https://services.healthtech.dtu.dk/services/DeepTMHMM-1.0/)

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

**Local environment (this machine):**
- Python interpreter: `/data2026/zhqin/ZymeScientist_dev/ZymeKit/data/enzyme_properties/localization_and_topology/deeptmhmm/env/bin/python`
- Assets / weights path: `/data2026/zhqin/ZymeScientist_dev/ZymeKit/data/enzyme_properties/localization_and_topology/deeptmhmm/DeepTMHMM-Academic-License-v1.0`

## Quickstart

Run `deeptmhmm` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/localization_and_topology/deeptmhmm/examples/request.json").read_text()) if Path("tools/enzyme_properties/localization_and_topology/deeptmhmm/examples/request.json").exists() else {}
result = zymekit.run("deeptmhmm", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run deeptmhmm --input tools/enzyme_properties/localization_and_topology/deeptmhmm/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://services.healthtech.dtu.dk/services/DeepTMHMM-1.0/
- https://dtu.biolib.com/DeepTMHMM
- https://doi.org/10.1101/2022.04.08.487609
```

### License

```yaml
data: unverified
redistribution: DTU states that its hosted service is free for academic and commercial
  users. DTU requires a commercial license for local commercial use and exempts academic
  users from that requirement. No redistribution grant for local code, models or data
  was verified here.
reference: https://services.healthtech.dtu.dk/services/DeepTMHMM-1.0/
software: DTU terms for hosted and local use
weights: Academic release 1.0, non-commercial academic use only. See ESM-License.txt for the embedded encoder.
```

### Citation

```bibtex
@misc{deeptmhmm,
  title = {DeepTMHMM},
  howpublished = {\url{https://dtu.biolib.com/DeepTMHMM}}
}
```
