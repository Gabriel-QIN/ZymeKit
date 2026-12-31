# ESM-IF1

![ESM-IF1 Banner](assets/banner.jpg)

**ESM-IF1** is a structure-conditioned inverse-folding model that scores and generates amino-acid sequences compatible with a target 3D protein backbone.

ESM-IF1 combines a Geometric Vector Perceptron (GVP-GNN) encoder over backbone atom coordinates ($N, C_\alpha, C$) with a 12-layer encoder–decoder Transformer trained on millions of AlphaFold2-predicted structures from UniRef50 alongside experimental structures. It learns an autoregressive conditional distribution over sequences $x = (x_1, \dots, x_L)$ given backbone geometry $X$:

$$\log p_\theta(x \mid X) = \sum_{i=1}^{L} \log p_\theta(x_i \mid x_{<i}, X).$$

Sampling at temperature $T > 0$ draws each residue from $p_T(a) \propto \exp(\ell_a / T)$, controlling the trade-off between sequence diversity and high-likelihood recovery.

In enzyme discovery and engineering, ESM-IF1 enables zero-shot mutational effect scoring on fixed backbones, fold-aware sequence redesign for stability and expression, ranking of homologous or designed scaffolds by sequence–structure compatibility, and generation of diverse candidate sequences for experimental screening.

**In ZymeKit:** The standalone wrapper runs local inference with `esm_if1_gvp4_t16_142M_UR50.pt` given an input `pdb_path`, target `chain` (default `"A"`), optional `sequence`, `mode` (`score` or `sample`), `temperature`, `num_samples`, `device`, and `seed`. It returns per-residue and mean log-likelihoods in `score` mode, or sampled sequences paired with log-likelihoods and native sequence recovery in `sample` mode.

## Installation & Model Weights
- **Conda environment**: `zymeforge` (`/path/to/local_env`), providing `torch 2.11.0`, `esm 2.0.0`, `torch_geometric 2.8.1`, and `biotite 1.6.0`.
- **Model weights**: `esm_if1_gvp4_t16_142M_UR50.pt` (1.7 GB) stored at `data/protein_engineering/inverse_folding/esm_if1/assets/esm_if1_gvp4_t16_142M_UR50.pt`.
- **Environment variable**: Set `ESM_IF1_DATA` to override the checkpoint path or parent directory.
- **Compatibility note**: `api.py` registers `biotite.structure.filter_backbone = biotite.structure.filter_peptide_backbone` before importing `esm.inverse_folding` for `biotite >= 1.0`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esm_if1 --example
python zymekit.py run esm_if1 --file tools/protein_engineering/inverse_folding/esm_if1/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/esm_if1
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | Yes | — | Path to an input PDB structure file. |
| `chain` | `string` | No | `A` | Chain identifier to extract backbone coordinates from. |
| `sequence` | `string` | No | — | Optional amino-acid sequence to score (defaults to the native chain sequence). |
| `mode` | `string` | No | `score` | Operation mode: 'score' for log-likelihood evaluation or 'sample' for sequence generation. |
| `temperature` | `number` | No | `1.0` | Sampling temperature (> 0) used when mode='sample'. |
| `num_samples` | `integer` | No | `1` | Number of sequences to sample when mode='sample' (1 to 16). |
| `device` | `string` | No | `cpu` | Execution device. |
| `seed` | `integer` | No | `0` | Random seed for reproducible sampling. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured JSON result returned by `api.run(...)`; see `api.py` and `example.ipynb`. |

## Limitations & Troubleshooting
- Supports CPU and CUDA (`device="cpu"`, `"cuda"`, or `"auto"`). GPU is recommended for large proteins or high `num_samples`.
- Single-chain backbone conditioning only in this wrapper; non-canonical residues and HETATM ligands are ignored.
- If `biotite` raises `AttributeError: module 'biotite.structure' has no attribute 'filter_backbone'`, invoke through `api.py` which applies the alias automatically.

## Sources & Citation

**Source**:
- https://github.com/facebookresearch/esm

**License**: MIT

**Citation**:
```bibtex
@inproceedings{hsu2022learning,
  title = {Learning inverse folding from millions of predicted structures},
  author = {Hsu, Chloe and Verkuil, Robert and Liu, Jason and Lin, Zeming and Hie, Brian and Sercu, Tom and Lerer, Adam and Rives, Alexander},
  booktitle = {International Conference on Machine Learning},
  pages = {8946--8970},
  year = {2022}
}
```
