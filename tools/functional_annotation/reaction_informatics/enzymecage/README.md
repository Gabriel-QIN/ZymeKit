# EnzymeCAGE

Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (GVP geometric pocket + ESM-C 600M + DRFP features). Upstream repository: <https://github.com/GENTEL-lab/EnzymeCAGE>.

## What It Does

Score enzyme-reaction compatibility pairs using pretrained EnzymeCAGE (geometric pocket GVP + ESM-C 600M + DRFP features).

**Scientific use cases:**

Prioritize candidate enzymes for a target biochemical reaction, evaluate domain-specific fine-tuned checkpoints (e.g., P450, phosphatase, terpene), or benchmark pocket-reaction interaction models locally.

- **Inputs:** `reaction_smiles`, `enzyme_ids`, `feature_dir`, `checkpoint`, `batch_size`, `device`.

- **Outputs:** `model`, `inference_executed`, `device`, `score_type`, `num_pairs`, `predictions`.

## How It Works

EnzymeCAGE combines 3D catalytic pocket geometry encoded via a Geometric Vector Perceptron (GVP), protein language model representations (ESM-C 600M), and differential reaction fingerprints (DRFP) with geometric interaction modules to predict enzyme-reaction compatibility probabilities. Given the learned enzyme representation $\mathbf{z}_e$ and reaction representation $\mathbf{z}_r$, the compatibility score is computed via temperature-scaled contrastive cosine similarity / sigmoid:

$$s(e, r) = \frac{\mathbf{z}_e^\top \mathbf{z}_r}{\lVert \mathbf{z}_e \rVert_2 \lVert \mathbf{z}_r \rVert_2}, \quad \hat{p}(e, r) = \sigma\!\left(f_{\mathrm{int}}(\mathbf{z}_e, \mathbf{z}_r)\right)$$

![EnzymeCAGE architecture overview](https://raw.githubusercontent.com/GENTEL-lab/EnzymeCAGE/84997aab938d1c93fee21501ddc5325b5a15402d/image/EnzymeCAGE.jpg)

*Image source: official [EnzymeCAGE repository](https://github.com/GENTEL-lab/EnzymeCAGE).*

EnzymeCAGE integrates enzyme active-site representations with reaction SMILES features to predict enzyme–reaction catalytic compatibility.

## Installation & Model Weights

Use the `zymeforge` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `ENZYMECAGE_DATA` to the directory containing `checkpoints/pretrain/seed_42/epoch_19.pth`.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

The minimal EnzymeCAGE runtime is bundled in `enzymecage_runtime/` and the compact demo feature bundle is included in `examples/demo_bundle/`. Pretrained weights (`epoch_19.pth`) are loaded from `ENZYMECAGE_DATA`. Requires PyTorch, PyTorch Geometric, and pandas.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("enzymecage", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run enzymecage --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/enzymecage
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/GENTEL-lab/EnzymeCAGE
- https://github.com/GENTEL-lab/EnzymeCAGE/tree/84997aab938d1c93fee21501ddc5325b5a15402d
- https://github.com/GENTEL-lab/EnzymeCAGE/blob/84997aab938d1c93fee21501ddc5325b5a15402d/LICENSE
- https://github.com/GENTEL-lab/EnzymeCAGE/blob/84997aab938d1c93fee21501ddc5325b5a15402d/README.md#citation
upstream_images:
  overview: https://github.com/GENTEL-lab/EnzymeCAGE/blob/84997aab938d1c93fee21501ddc5325b5a15402d/image/EnzymeCAGE.jpg
```

### License

```yaml
software: The upstream license includes custom restrictions beyond its CC BY-NC 4.0 heading. The CSV audit uses independent code.
weights: Restricted. No checkpoints are used by the CSV audit.
data: The bundled CSV is illustrative and contains no model outputs. The upstream README restricts commercial use of the model and data.
outputs: The license limits use of covered outputs and derivatives to influence other large language models, protein structure prediction technologies and similar third-party models.
redistribution: Review the noncommercial, drug discovery, drug development and output restrictions in the complete license. This entry covers only local checks of authorized materials.
artwork: The upstream illustration is linked at its source. No separate right to reproduce it was established.
reference: https://github.com/GENTEL-lab/EnzymeCAGE/blob/84997aab938d1c93fee21501ddc5325b5a15402d/LICENSE
```

### Citation

```bibtex
@misc{enzymecage,
  title = {{EnzymeCAGE}},
  howpublished = {\url{https://github.com/GENTEL-lab/EnzymeCAGE/tree/84997aab938d1c93fee21501ddc5325b5a15402d}},
  note = {Source revision 84997aab938d1c93fee21501ddc5325b5a15402d}
}

@article{enzymecage_paper,
  title = {{A geometric foundation model for enzyme retrieval with evolutionary insights}},
  author = {Liu, Yong and Hua, Chenqing and Xu, Menglong and Zeng, Tao and Rao, Jiahua and Zhang, Zhongyue and Wu, Ruibo and Weng, Jing-Ke and Coley, Connor W. and Zheng, Shuangjia},
  journal = {Nature Catalysis},
  year = {2026}
}
```
