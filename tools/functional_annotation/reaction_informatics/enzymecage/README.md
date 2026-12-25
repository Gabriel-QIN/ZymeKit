# EnzymeCAGE

![EnzymeCAGE Banner](assets/banner.jpg)

**EnzymeCAGE** is a geometric foundation model for enzyme retrieval that predicts catalytic compatibility between enzyme active-site pockets and target biochemical reactions.

EnzymeCAGE combines 3D catalytic pocket geometry encoded via a Geometric Vector Perceptron (GVP), ESM-C 600M protein language model representations, and differential reaction fingerprints (DRFP) with geometric interaction modules to compute enzyme–reaction compatibility scores:

$$s(e, r) = \frac{\mathbf{z}_e^\top \mathbf{z}_r}{\lVert \mathbf{z}_e \rVert_2 \lVert \mathbf{z}_r \rVert_2}, \quad \hat{p}(e, r) = \sigma\!\left(f_{\mathrm{int}}(\mathbf{z}_e, \mathbf{z}_r)\right)$$

In enzyme discovery and engineering, EnzymeCAGE prioritizes candidate biocatalysts for specific reactions, supports evaluation of family-specific fine-tuned checkpoints (such as P450s, phosphatases, and terpene synthases), and enables pocket-aware virtual enzyme screening.

**In ZymeKit:** This wrapper runs local PyTorch Geometric inference with a pretrained EnzymeCAGE checkpoint on CPU or CUDA over precomputed pocket and reaction feature bundles (defaulting to the bundled demo feature set, with optional filtering by `reaction_smiles`, `enzyme_ids`, `feature_dir`, and `checkpoint`) to return ranked enzyme–reaction compatibility predictions.

## Installation & Model Weights

Use the `zymeforge` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `ENZYMECAGE_DATA` to the directory containing `checkpoints/pretrain/seed_42/epoch_19.pth`.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

The minimal EnzymeCAGE runtime is bundled in `enzymecage_runtime/` and the compact demo feature bundle is included in `examples/demo_bundle/`. Pretrained weights (`epoch_19.pth`) are loaded from `ENZYMECAGE_DATA`. Requires PyTorch, PyTorch Geometric, and pandas.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run enzymecage --example
python zymekit.py run enzymecage --file tools/functional_annotation/reaction_informatics/enzymecage/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/enzymecage
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `reaction_smiles` | `string | null` | No | `None` | Optional reaction SMILES filter present in the precomputed feature bundle. |
| `enzyme_ids` | `array | null` | No | `None` | Optional list of UniProt IDs to score from the precomputed feature bundle. |
| `feature_dir` | `string | null` | No | `None` | Optional directory containing mining.csv and feature/ subdirectories. Defaults to the bundled demo feature set. |
| `checkpoint` | `string | null` | No | `None` | Optional checkpoint path (absolute or relative to ENZYMECAGE_DATA). Defaults to checkpoints/pretrain/seed_42/epoch_19.pth. |
| `batch_size` | `integer` | No | `16` | Batch size for PyTorch Geometric inference. |
| `device` | `string` | No | `'cpu'` | Compute device for EnzymeCAGE inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `score_type` | `string` |  |
| `num_pairs` | `integer` |  |
| `predictions` | `array` |  |

## Limitations & Troubleshooting

**Hardware:** Verified on both Linux x86-64 CPU and NVIDIA GPU.

This standalone API consumes precomputed protein (GVP, ESM-C 600M) and reaction (DRFP, 3D conformation, reacting center) feature bundles rather than running P2Rank/ESM-C feature extraction online.

**Troubleshooting:**

Ensure `ENZYMECAGE_DATA` contains `checkpoints/pretrain/seed_42/epoch_19.pth` and include `zymeforge/lib` in `LD_LIBRARY_PATH` if a shared library symbol is missing.

## Sources & Citation

**Source**:
- https://github.com/GENTEL-lab/EnzymeCAGE

**License**: Custom non-commercial license (custom restrictions beyond CC BY-NC 4.0; see repository LICENSE)

**Citation**:
```bibtex
@article{enzymecage_paper,
  title = {A geometric foundation model for enzyme retrieval with evolutionary insights},
  author = {Liu, Yong and Hua, Chenqing and Xu, Menglong and Zeng, Tao and Rao, Jiahua and Zhang, Zhongyue and Wu, Ruibo and Weng, Jing-Ke and Coley, Connor W. and Zheng, Shuangjia},
  journal = {Nature Catalysis},
  year = {2026}
}
```
