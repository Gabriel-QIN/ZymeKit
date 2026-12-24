# OpenDDE v1

Predicts all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, `opendde_v1`) or inspects the local model manifest.

![OpenDDE Banner](assets/banner.jpg)

## What It Does

**OpenDDE v1** (v1.2.0, `opendde_v1`) is an Apache-2.0 licensed all-atom biomolecular structure prediction model designed for permissive academic and commercial deployment. Offering both a general-purpose checkpoint (`opendde.pt`) and a specialized antibody–antigen checkpoint (`opendde_abag.pt`), it provides accessible Pairformer-and-diffusion folding for protein engineering, enzyme characterization, and biologics discovery.

**Supported operations in ZymeKit:**
- `operation='predict'`: runs all-atom structure prediction from a single amino-acid `sequence` using `opendde.pt` or `opendde_abag.pt`, returning `cif_text`, `num_atoms`, `confidence`, and `elapsed_seconds`.
- `operation='inspect_manifest'`: inspects the local model manifest metadata to verify checkpoint availability without loading weights.

**Scientific use cases:**
1. Apache-2.0 licensed all-atom structure prediction for commercial or academic drug discovery.
2. Antibody–antigen complex modeling using the specialized `opendde_abag.pt` checkpoint.
3. Lightweight manifest inspection to verify local checkpoint availability before GPU jobs.

- **Inputs**: A single amino acid `sequence`, `checkpoint` (`opendde.pt` or `opendde_abag.pt`), `n_cycle`, `n_step`, `n_sample`, and `seed` for `operation='predict'`; or `operation='inspect_manifest'`.
- **Outputs**: `cif_text`, `num_atoms`, `confidence` dictionary, `elapsed_seconds`, or the local `manifest` metadata.

## How It Works

OpenDDE v1 pairs a recycled **Pairformer** trunk (`n_cycle` iterations) that builds rich single-residue and pairwise representations $s^{(R)}, z^{(R)}$ with a diffusion denoising decoder. Starting from noisy atomic coordinates, the decoder runs `n_step` reverse diffusion steps across `n_sample` independent trajectories to generate all-atom mmCIF structures and accompanying confidence metrics:

$$
x_{t-1} = \mathcal{D}_\theta\bigl(x_t, \, s^{(R)}, \, z^{(R)}, \, t\bigr), \quad t = n_{\mathrm{step}}, \dots, 1
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch`, `opendde`, `rdkit`, `Bio`, `biotite`, `scipy`, `pandas`, `sklearn`, `pydantic`, `optree`, `networkx`).
- **Model weights**: `$OPENDDE_DATA/checkpoint/opendde.pt` and `opendde_abag.pt` (Apache-2.0).
- **Key env vars**: `OPENDDE_DATA`, `TOOL_PREFIX`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("opendde", {"operation": "inspect_manifest", "device": "cpu"})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run opendde --args '{"operation": "inspect_manifest", "device": "cpu"}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"operation": "inspect_manifest", "device": "cpu"})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/aurekaresearch/OpenDDE
- https://github.com/aurekaresearch/OpenDDE/tree/bc9ebfa96f775b882e401cec708200b11ecb9588
- https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/LICENSE
- https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/LICENSE-OpenDDE-v2.md
- https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/README.md#license
- https://arxiv.org/abs/2607.03787
upstream_images:
  benchmarks: https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/assets/opendde_v2_benchmarks.png
```

### License

```yaml
software: Apache-2.0 for the code and documentation identified in the original license table.
reference: https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/LICENSE
weights: Apache-2.0 for v1. OpenDDE-v2 Community License for the v2 materials and model derivatives it covers.
weights_reference: https://github.com/aurekaresearch/OpenDDE/blob/bc9ebfa96f775b882e401cec708200b11ecb9588/LICENSE-OpenDDE-v2.md
data: Review each third-party component or dataset separately.
redistribution: Review the current license and release manifest. The v2 terms require copyright and license retention for substantial redistribution and additional identification for model derivatives.
external_service: Sections 3 and 7 distinguish hosting providers, who need a prior signed agreement, from other providers who may qualify for interim authorization with notice.
artwork: Check image rights separately. The v2 license does not grant rights to Aureka logos.
```

### Citation

```bibtex
@misc{opendde,
  title = {{OpenDDE}},
  howpublished = {\url{https://github.com/aurekaresearch/OpenDDE/tree/bc9ebfa96f775b882e401cec708200b11ecb9588}},
  note = {Source revision bc9ebfa96f775b882e401cec708200b11ecb9588}
}

@misc{opendde_paper,
  author = {{Aureka AI OpenDDE project}},
  title = {{Folding, Reasoning, and Scaling with Open-source Drug Discovery Engine}},
  year = {2026},
  url = {https://arxiv.org/abs/2607.03787}
}
```
