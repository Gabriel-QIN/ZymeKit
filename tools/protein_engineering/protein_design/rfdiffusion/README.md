# RFdiffusion

Standalone Python API (`api.py`).

Denoising diffusion probabilistic model on $SE(3)$ for de novo protein backbone design ([RosettaCommons/RFdiffusion](https://github.com/RosettaCommons/RFdiffusion)).

## What It Does

RFdiffusion is a denoising diffusion probabilistic model on $SE(3)$ that generates de novo protein backbones with high experimental designability, ranging from unconditional folds to symmetric assemblies and motif-scaffolded binders. It is a foundational backbone generator in modern protein engineering pipelines, typically paired with inverse-folding tools such as ProteinMPNN for sequence design.

In ZymeKit, the standalone API accepts a backbone `contigs` specification (for example, `"20-20"`), `num_designs` (1–10), reverse diffusion `timesteps` (15–200), `device`, and `seed`. It returns the full PDB text of each generated backbone together with `residue_count` and per-design metadata in `designs`.

**Scientific use cases:**
- Unconditional de novo protein backbone generation across specified chain lengths.
- Generating diverse structural folds for subsequent ProteinMPNN sequence design.
- Rapid smoke-testing of end-to-end design pipelines using short contig specifications.

## How It Works

RFdiffusion fine-tunes RoseTTAFold structure-prediction weights into a generative reverse diffusion process over rigid-body residue frames $T_i = (R_i, \mathbf{t}_i) \in SE(3)$. Starting from noisy coordinates and orientations, each denoising step updates translations under a Euclidean Gaussian kernel and rotations on $SO(3)$ under an $\mathrm{IGSO(3)}$ kernel:

$$p_\theta\!\left(T^{(t-1)} \mid T^{(t)}\right) = \mathcal{N}\!\left(\mathbf{t}^{(t-1)}; \mu_\theta(\mathbf{t}^{(t)}, t), \sigma_t^2 I\right) \cdot \mathrm{IGSO(3)}\!\left(R^{(t-1)}; \hat{R}_\theta(R^{(t)}, t), \tilde{\beta}_t\right).$$

Iterating this reverse process yields physically coherent protein backbones ready for sequence assignment and refolding validation.

## Installation & Model Weights
- **Environment**: Dedicated Conda environment (commonly `SE3nv`) with PyTorch, SE3-Transformer, DGL, Hydra, and `rfdiffusion` installed in editable mode.
- **Check environment & assets**: `PYTHON_BIN=/path/to/SE3nv/bin/python RFDIFFUSION_DATA=/path/to/RFdiffusion bash install.sh --check`
- **Model weights**: `Base_ckpt.pt` inside `$RFDIFFUSION_DATA/models/` (download from the Rosetta Commons archive).

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("rfdiffusion", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run rfdiffusion @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/protein_design/rfdiffusion/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `contigs` | `string` | No | `20-20` | RFdiffusion contigmap.contigs specification, e.g. '20-20' for an unconditional 20-residue backbone. |
| `num_designs` | `integer` | No | `1` | Number of backbone designs to generate. |
| `timesteps` | `integer` | No | `15` | Number of reverse diffusion timesteps (diffuser.T, minimum 15). |
| `device` | `string` | No | `cpu` | Compute device. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `seed` | `integer` | No | `0` | Starting design index and deterministic random seed. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `checkpoint` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `contigs` | `string` |  |
| `num_designs` | `integer` |  |
| `timesteps` | `integer` |  |
| `seed` | `integer` |  |
| `residue_count` | `integer` |  |
| `pdb` | `string` |  |
| `designs` | `array` |  |

## Limitations & Troubleshooting
- This wrapper exposes unconditional backbone generation with `Base_ckpt.pt` only (no motif scaffolding, symmetry, or binder hotspot configs in `schema.json`).
- Short `timesteps` (e.g., `15`) are intended for fast smoke testing, not production-quality folds.
- A CUDA GPU is strongly recommended for longer proteins or 50+ diffusion steps.

## Sources, License, and Citation

### Sources

```yaml
references: []
status: Public source for this release has not been verified.
catalog_id: rfdiffusion
web_id: rfdiffusion
source_record: native
attribution: Watson et al. (2023). *De novo design of protein structure and function with RFdiffusion*.
  Nature 620, 1089–1100. The source revision in the inventory is unverified.
```

### License

```yaml
data: unverified
redistribution: A publication citation does not grant rights to software, data or checkpoints. Terms for
  the specific recorded distribution remain unverified.
reference: unverified
software: unverified
weights: unverified
documentation_images: No third-party artwork included. Image rights have not been verified.
packaging: Catalog documentation only. No source distribution, program, data or model weights are bundled.
```

### Citation

```bibtex
@article{rfdiffusion,
  title = {De novo design of protein structure and function with {RFdiffusion}},
  author = {Watson, Joseph L. and others},
  journal = {Nature},
  volume = {620},
  pages = {1089--1100},
  year = {2023},
  note = {Method citation only. The catalog does not identify the source revision.}
}
```
