# PRIME

![PRIME Banner](assets/banner.jpg)

**PRIME** is a probe-based deep-learning predictor for identifying three-dimensional protein metal-binding sites across 14 biologically and catalytically important metal ions (`CA`, `CD`, `CO`, `CU`, `CU1`, `FE`, `FE2`, `HG`, `K`, `MG`, `MN`, `NA`, `NI`, and `ZN`). By predicting exact 3D ion-binding coordinates directly from experimental or predicted structures—including *apo* models lacking bound metals—it supports metalloprotein annotation and active-site characterization.

Rather than classifying residues in isolation, PRIME evaluates candidate 3D probe coordinates distributed around the protein structure. At each probe position $\mathbf{x}$, it encodes the surrounding structural and sequence environment $\mathcal{S}$ using pretrained representations and scores it with a metal-specific ResNet-152 classifier trained with hard mining and false-positive penalties, exporting high-scoring spatial peaks as predicted ion coordinates in PDB format:

$$s_m(\mathbf{x}) = P_\theta(\text{metal } m \text{ binds at } \mathbf{x} \mid \mathcal{S})$$

In enzyme discovery and engineering, PRIME is used to identify catalytic or structural $\mathrm{Zn}^{2+}$, $\mathrm{Ca}^{2+}$, $\mathrm{Mg}^{2+}$, $\mathrm{Fe}^{2+}$, or $\mathrm{Cu}^{2+}$ binding sites from *apo* crystal structures or predicted models, screen uncharacterized metalloenzymes across all 14 supported metal ions, and guide coordination-shell engineering.

**In ZymeKit:** This wrapper runs the local `prime` binary on a PDB or mmCIF structure file (`pdb_path`) and target `chain` for either a single specified `metal` (`operation="predict"`) or all 14 supported metal ions (`operation="predict_all"`), with configurable `out_dir`, `batch_size`, `no_compile`, and `device`, returning the list of generated `predicted_pdbs`.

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

Run via the unified CLI (`--json`) or Python API:

```bash
python zymekit.py run prime --json '{"pdb_path": "12ca.cif", "chain": "A", "metal": "ZN"}'
```

```python
from zymekit import run

result = run("prime", pdb_path="12ca.cif", chain="A", metal="ZN")
print(result)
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

## Sources & Citation

**Source**:
- https://github.com/xu-shi-jie/prime
- https://huggingface.co/xushijie/prime
- https://doi.org/10.1101/2025.10.04.680417

**License**: MIT

**Citation**:
```bibtex
@article{xu2025prime,
  title = {Probe-Based Identification of Metal-Binding Sites Using Deep Learning Representations},
  author = {Xu, Shijie and Onoda, Akira},
  journal = {bioRxiv},
  year = {2025},
  doi = {10.1101/2025.10.04.680417}
}
```
