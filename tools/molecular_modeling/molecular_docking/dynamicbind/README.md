# DynamicBind

![DynamicBind Banner](assets/banner.jpg)

**DynamicBind** is an SE(3)-equivariant geometric diffusion model for induced-fit protein–ligand docking that recovers ligand-specific holo pocket conformations directly from unbound or AlphaFold-predicted receptor structures.

Unlike rigid-receptor docking methods that hold protein coordinates fixed, DynamicBind performs reverse diffusion simultaneously over ligand translations, rotations, and torsion angles alongside receptor residue backbone frames and side-chain $\chi$ torsion angles conditioned on ESM-2 sequence representations. Generated poses are scored for both structural confidence (`lddt`) and predicted binding affinity (`pKd` / affinity units).

In enzyme discovery and engineering, DynamicBind models conformational changes in flexible active-site loops and gating side chains upon substrate binding, supporting cryptic pocket exploration, induced-fit substrate pose generation, and ligand-specific conformational ranking.

**In ZymeKit:** The standalone wrapper runs receptor PDB preparation (`clean_pdb.py --no_fix`), ESM-2 per-residue feature extraction (`esm2_t33_650M_UR50D`), and equivariant diffusion docking (`inference.py --protein_dynamic`) from a protein PDB (`pdb_path` or `pdb_text`) and `ligand_smiles`, returning ranked flexible receptor PDBs, docked ligand SDFs, and predicted `lddt` and affinity scores.

## Installation & Model Weights

- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`torch`, `torch-geometric`, `e3nn`, `rdkit`, `biopython`, `fair-esm`, `spyrmsd`).
- **Model weights**: Download `workdir.zip` from Zenodo ([v2: 10183369](https://zenodo.org/records/10183369) or [v1: 10137507](https://zenodo.org/records/10137507)) and extract it into `DYNAMICBIND_DATA/workdir/`. Reuse cached `esm2_t33_650M_UR50D.pt` weights under `TORCH_HOME` or `DYNAMICBIND_DATA/esm_models/checkpoints/`.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify dynamicbind
python zymekit.py run dynamicbind --example
python zymekit.py run dynamicbind --file tools/molecular_modeling/molecular_docking/dynamicbind/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["predicted_affinity"], len(result["poses"]))
```

```bash
cd tools/molecular_modeling/molecular_docking/dynamicbind
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `ligand_smiles` | `string` | Yes | — | Ligand SMILES string. |
| `pdb_path` | `string \| null` | No | `null` | Path to receptor PDB file. |
| `pdb_text` | `string \| null` | No | `null` | Inline receptor PDB content (alternative to `pdb_path`). |
| `samples` | `integer` | No | `5` | Number of complex diffusion samples (`1..40`). |
| `inference_steps` | `integer` | No | `20` | Number of reverse-diffusion steps (`5..40`). |
| `device` | `string` | No | `"auto"` | Compute device (`"auto"`, `"cuda"`, or `"cpu"`). |
| `seed` | `integer` | No | `42` | Random seed for deterministic sampling. |
| `rigid_protein` | `boolean` | No | `false` | Hold receptor coordinates fixed in the final step. |
| `model_variant` | `string` | No | `"v1"` | Checkpoint variant (`"v1"` or `"paper"`). |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model identifier including checkpoint variant. |
| `inference_executed` | `boolean` | Always `true` on successful execution. |
| `device` | `string` | Actual compute device (`"cpu"` or `"cuda"`). |
| `source_pdb` | `string` | Source receptor filename or `"inline_pdb_text"`. |
| `ligand_smiles` | `string` | Canonicalized RDKit SMILES string. |
| `samples` | `integer` | Number of diffusion samples generated. |
| `inference_steps` | `integer` | Number of reverse-diffusion steps run. |
| `predicted_affinity` | `number` | Weighted binding affinity prediction across poses. |
| `poses` | `array` | Ranked docked poses with `rank`, `lddt`, `affinity`, `ligand_sdf`, and `receptor_pdb`. |

## Limitations & Troubleshooting

- Requires pretrained DynamicBind model checkpoints (`workdir.zip`) from Zenodo under `DYNAMICBIND_DATA/workdir/`.
- GPU execution is strongly recommended for ESM-2 embedding extraction and equivariant diffusion sampling.
- Post-diffusion OpenMM/Amber relaxation is omitted in this wrapper (`clean_pdb.py --no_fix`) so inference runs in a single environment.

## Sources & Citation

**Source**:
- https://github.com/luwei0917/DynamicBind
- https://zenodo.org/records/10183369

**License**: MIT

**Citation**:
```bibtex
@article{lu2024dynamicbind,
  title = {DynamicBind: predicting ligand-specific protein-ligand complex structure with a deep equivariant generative model},
  author = {Lu, Wei and Zhang, Jixian and Huang, Weifeng and Zhang, Ziqiao and Jia, Xiangyu and Wang, Zhenyu and Shi, Leilei and Li, Chengtao and Wolynes, Peter G and Zheng, Shuangjia},
  journal = {Nature Communications},
  volume = {15},
  number = {1},
  pages = {1071},
  year = {2024},
  doi = {10.1038/s41467-024-45461-2}
}
```
