# RFdiffusion

![RFdiffusion Banner](assets/banner.jpg)

**RFdiffusion** is a denoising diffusion probabilistic model on $SE(3)$ that generates de novo protein backbones ranging from unconditional folds to symmetric assemblies and motif-scaffolded binders.

RFdiffusion fine-tunes RoseTTAFold structure-prediction weights into a generative reverse diffusion process over rigid-body residue frames $T_i = (R_i, \mathbf{t}_i) \in SE(3)$. Starting from noisy coordinates and orientations, each denoising step updates translations under a Euclidean Gaussian kernel and rotations on $SO(3)$ under an $\mathrm{IGSO(3)}$ kernel:

$$p_\theta\!\left(T^{(t-1)} \mid T^{(t)}\right) = \mathcal{N}\!\left(\mathbf{t}^{(t-1)}; \mu_\theta(\mathbf{t}^{(t)}, t), \sigma_t^2 I\right) \cdot \mathrm{IGSO(3)}\!\left(R^{(t-1)}; \hat{R}_\theta(R^{(t)}, t), \tilde{\beta}_t\right).$$

Iterating this reverse process yields physically coherent protein backbones ready for sequence assignment and refolding validation.

In enzyme discovery and engineering, RFdiffusion generates novel protein scaffolds across target chain lengths, provides diverse de novo backbones for downstream sequence design with inverse-folding tools such as ProteinMPNN and LigandMPNN, and supports rapid prototyping of end-to-end generative design pipelines.

**In ZymeKit:** The standalone wrapper runs `scripts/run_inference.py` with `Base_ckpt.pt` for unconditional backbone generation given a `contigs` specification (default `"20-20"`), `num_designs` (1–10), reverse diffusion `timesteps` (15–200), `device`, and `seed`. It returns the generated PDB coordinates and `residue_count` for each backbone in `designs`.

## Installation & Model Weights
- **Environment**: Dedicated Conda environment (commonly `SE3nv`) with PyTorch, SE3-Transformer, DGL, Hydra, and `rfdiffusion` installed in editable mode.
- **Check environment & assets**: `PYTHON_BIN=/path/to/SE3nv/bin/python RFDIFFUSION_DATA=/path/to/RFdiffusion bash install.sh --check`
- **Model weights**: `Base_ckpt.pt` inside `$RFDIFFUSION_DATA/models/` (download from the Rosetta Commons archive).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rfdiffusion --example
python zymekit.py run rfdiffusion --file tools/protein_engineering/protein_design/rfdiffusion/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/protein_design/rfdiffusion
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/RosettaCommons/RFdiffusion
- https://doi.org/10.1038/s41586-023-06415-8

**Citation**:
```bibtex
@article{watson2023denovo,
  title = {De novo design of protein structure and function with {RFdiffusion}},
  author = {Watson, Joseph L. and Juergens, David and Bennett, Nathaniel R. and Trippe, Brian L. and Yim, Jason and Eisenach, Helen E. and Ahern, Woody and Borst, Andrew J. and Ragotte, Robert J. and Milles, Lukas F. and others},
  journal = {Nature},
  volume = {620},
  pages = {1089--1100},
  year = {2023},
  doi = {10.1038/s41586-023-06415-8}
}
```
