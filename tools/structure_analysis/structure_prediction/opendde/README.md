# OpenDDE

![OpenDDE Banner](assets/banner.jpg)

**OpenDDE** is an Apache-2.0 licensed all-atom biomolecular structure prediction engine designed for permissive academic and commercial deployment. Providing both a general-purpose checkpoint (`opendde.pt`) and an antibody–antigen checkpoint (`opendde_abag.pt`), it offers accessible diffusion-based structural modeling without non-commercial weight restrictions.

OpenDDE v1 pairs a recycled Pairformer trunk (`n_cycle` iterations) that builds single-residue and pairwise representations $s^{(R)}, z^{(R)}$ with a diffusion denoising decoder. Starting from noisy atomic coordinates, the decoder runs `n_step` reverse diffusion steps across `n_sample` independent trajectories to generate all-atom mmCIF structures and accompanying confidence metrics:

$$
x_{t-1} = \mathcal{D}_\theta\bigl(x_t, \, s^{(R)}, \, z^{(R)}, \, t\bigr), \quad t = n_{\mathrm{step}}, \dots, 1
$$

In enzyme discovery and engineering, OpenDDE enables permissively licensed 3D structure prediction for candidate enzymes, designed variants, and protein–protein complexes, supporting commercial and academic workflows that require open model checkpoints and local execution.

**In ZymeKit:** This wrapper runs OpenDDE v1.2.0 (`opendde_v1`) with `operation="predict"` on a single amino acid `sequence` using `opendde.pt` or `opendde_abag.pt` (with configurable `n_cycle`, `n_step`, `n_sample`, `seed`, `use_msa`, and `device`) to return `cif_text`, `num_atoms`, `confidence`, and `elapsed_seconds`, or checks local checkpoint metadata without loading weights via `operation="inspect_manifest"`.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch`, `opendde`, `rdkit`, `Bio`, `biotite`, `scipy`, `pandas`, `sklearn`, `pydantic`, `optree`, `networkx`).
- **Model weights**: `$OPENDDE_DATA/checkpoint/opendde.pt` and `opendde_abag.pt` (Apache-2.0).
- **Key env vars**: `OPENDDE_DATA`, `TOOL_PREFIX`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run opendde --example
python zymekit.py run opendde --file tools/structure_analysis/structure_prediction/opendde/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/opendde
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string (predict, inspect_manifest)` | No | `predict` | Operation to execute: run structure prediction ('predict') or inspect the local OpenDDE v1 model manifest ('inspect_manifest'). |
| `sequence` | `string / null` | No | `null` | Single protein amino acid sequence (convenience input for single-chain prediction). |
| `name` | `string` | No | `opendde_job` | Job identifier used in output filenames and metadata. |
| `checkpoint` | `string (opendde.pt, opendde_abag.pt)` | No | `opendde.pt` | OpenDDE v1 Apache-2.0 checkpoint filename under OPENDDE_DATA/checkpoint/. |
| `n_cycle` | `integer` | No | `1` | Number of recycling iterations in the Pairformer trunk. |
| `n_step` | `integer` | No | `20` | Number of diffusion denoising steps. |
| `n_sample` | `integer` | No | `1` | Number of diffusion samples to generate. |
| `seed` | `integer` | No | `42` | Random seed for reproducible structure prediction. |
| `device` | `string (cpu, auto, cuda)` | No | `cpu` | Execution device ('cpu', 'cuda', or 'auto'). |
| `use_msa` | `boolean` | No | `False` | Whether to enable MSA features (requires precomputed MSA or search databases). |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `ok` | `boolean` |  |
| `tool` | `string` |  |
| `operation` | `string` |  |
| `model` | `string` |  |
| `license` | `string` |  |
| `device` | `string` |  |
| `inference_executed` | `boolean` |  |
| `name` | `string` |  |
| `checkpoint` | `string` |  |
| `sequence_length` | `integer` |  |
| `cif_text` | `string` |  |
| `num_atoms` | `integer` |  |
| `confidence` | `object` |  |
| `manifest` | `object` |  |
| `elapsed_seconds` | `number` |  |
| `error` | `string` |  |

## Limitations & Troubleshooting

- Requires the full `opendde` Python dependency stack and local checkpoint files under `OPENDDE_DATA`.
- `use_msa=true` requires precomputed MSAs or local search databases.

## Sources & Citation

**Source**:
- https://github.com/aurekaresearch/OpenDDE
- https://arxiv.org/abs/2607.03787

**License**: Apache-2.0 (OpenDDE v1 code and documentation)

**Citation**:
```bibtex
@misc{opendde_paper,
  author = {{Aureka AI OpenDDE project}},
  title = {{Folding, Reasoning, and Scaling with Open-source Drug Discovery Engine}},
  year = {2026},
  url = {https://arxiv.org/abs/2607.03787}
}
```
