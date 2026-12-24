# PRIME

Predict protein metal-binding sites across 14 metal ions using probe-based deep learning representations.

## What It Does

**PRIME** is a probe-based deep-learning predictor for identifying protein metal-binding sites across 14 biologically and catalytically important metal ions (`CA`, `CD`, `CO`, `CU`, `CU1`, `FE`, `FE2`, `HG`, `K`, `MG`, `MN`, `NA`, `NI`, and `ZN`). Because metalloenzymes rely on precisely coordinated ions for both catalysis and structural stability, PRIME predicts exact 3D ion-binding coordinates directly from experimental or predicted protein structures—including *apo* models lacking bound metals—to support active-site annotation and metalloprotein engineering.

**Supported operations in ZymeKit:**
- Predicts binding coordinates for a specified target metal ion on a `PDB` or `mmCIF` structure and chain ID.
- `operation="predict_all"`: screens a protein structure across all 14 supported metal ions in a single workflow.

**Scientific use cases:**
- Identifying catalytic or structural Zn²⁺, Ca²⁺, Mg²⁺, Fe²⁺, or Cu²⁺ sites directly from experimental or predicted structures.
- Screening an uncharacterized enzyme across all 14 supported metal ions with `operation="predict_all"`.

- **Inputs**: A protein structure (`PDB` or `mmCIF`), chain ID, and target metal ion (`CA`, `CD`, `CO`, `CU`, `CU1`, `FE`, `FE2`, `HG`, `K`, `MG`, `MN`, `NA`, `NI`, `ZN`) or `predict_all`.
- **Outputs**: Predicted metal-ion coordinates written as `<name>-prime-<metal>.pdb`.

## How It Works

PRIME evaluates candidate 3D probe coordinates distributed around the protein structure rather than classifying individual residues in isolation. At each probe position $\mathbf{x}$, it encodes the surrounding structural and sequence environment $\mathcal{S}$ using pretrained representations and scores it with a metal-specific ResNet-152 classifier trained with hard mining and false-positive penalties to suppress spurious surface contacts. High-scoring spatial peaks are exported as predicted ion coordinates in PDB format.

$$s_m(\mathbf{x}) = P_\theta(\text{metal } m \text{ binds at } \mathbf{x} \mid \mathcal{S})$$

where $\mathcal{S}$ is the local protein representation around probe coordinate $\mathbf{x}$.

## Installation & Model Weights

Install via pip or Conda:

```bash
pip install prime-metal
# or
conda install -c conda-forge -c bioconda prime-metal
```

Model checkpoints (~6.5 GB) are downloaded from [Hugging Face Hub](https://huggingface.co/xushijie/prime) on first run, or pre-fetched with:

```bash
prime download ZN CA
```

Set `PRIME_HOME` to a directory containing `weights/` and `checkpoints/` to use pre-downloaded weights offline. A CUDA GPU is recommended.

## Quickstart

**CLI (`zymekit.py`)**

```bash
python zymekit.py run prime --pdb_path 12ca.cif --chain A --metal ZN
```

**Python (`zymekit`)**

```python
from zymekit import run
result = run("prime", pdb_path="12ca.cif", chain="A", metal="ZN")
```

**Standalone `api.py`**

```python
from api import call
resp = call(pdb_path="12ca.cif", chain="A", metal="ZN")
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | string | yes | — | Path to input PDB or mmCIF file |
| `chain` | string | no | `"A"` | Target chain ID |
| `metal` | string | no | `"ZN"` | One of 14 supported metals |
| `operation` | string | no | `"predict"` | `"predict"` or `"predict_all"` |
| `out_dir` | string | no | temp dir | Output directory |
| `prime_home` | string | no | `None` | Optional `PRIME_HOME` checkpoint directory |
| `batch_size` | integer | no | `32` | Probe inference batch size |
| `no_compile` | boolean | no | `true` | Disable `torch.compile` on small inputs |
| `device` | string | no | `"auto"` | `"cpu"`, `"cuda"`, or `"auto"` |

| Output Field | Type | Description |
|---|---|---|
| `operation` | string | Executed mode (`predict` or `predict_all`) |
| `metal` | string | Predicted metal ion or `"ALL"` |
| `predicted_pdbs` | list[string] | Paths to generated metal-ion PDB files |
| `inference_executed` | boolean | `true` when real PRIME inference completed |

## Limitations & Troubleshooting

- Requires the `prime` CLI (`prime-metal`) and ~6.5 GB of checkpoints from Hugging Face Hub; otherwise returns `BACKEND_UNAVAILABLE`.
- Does not symmetrize protein structures automatically (symmetry mates should be generated beforehand with names starting with `sym`).

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://github.com/xu-shi-jie/prime
  - https://huggingface.co/xushijie/prime
  - https://www.biorxiv.org/content/10.1101/2025.10.04.680417
```

### License

```yaml
software: MIT
reference: https://github.com/xu-shi-jie/prime/blob/main/LICENSE
weights: Check https://huggingface.co/xushijie/prime for checkpoint terms.
```

### Citation

```bibtex
@article{xu2025prime,
  title={Probe-Based Identification of Metal-Binding Sites Using Deep Learning Representations},
  author={Xu, Shijie and Onoda, Akira},
  journal={bioRxiv},
  year={2025},
  doi={10.1101/2025.10.04.680417}
}
```
