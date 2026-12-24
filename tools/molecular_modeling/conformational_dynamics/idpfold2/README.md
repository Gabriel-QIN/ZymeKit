# IDPFold2

Generates conformational ensembles of intrinsically disordered proteins (IDPs) and multimers from sequence using $\mathbb{R}^3$ flow matching with an AF3-style ProteinTransformer and ESM-2 embeddings. Upstream repository: [https://github.com/Junjie-Zhu/IDPFold2](https://github.com/Junjie-Zhu/IDPFold2).

## What It Does

- **Inputs**: Amino acid `sequence` (`:`-separated for multimers when `load_multimer=true`), `name`, `nsamples`, `max_batch_length`, `device`, and `seed`.
- **Outputs**: Multi-model PDB ensemble string (`pdb`), `sequence_length`, `num_models`, `ca_atom_count`, and resolved `device`.
- **Scientific use cases**:
  1. Sampling diverse conformational ensembles of intrinsically disordered regions (IDRs) and linkers.
  2. Generating starting structures for disordered enzyme tails or fuzzy complexes prior to MD simulation.
  3. Modeling disordered multimers using `load_multimer=true`.

## How It Works

IDPFold2 combines **ESM-2** sequence embeddings with an AlphaFold-3-style **ProteinTransformer** trained via **$\mathbb{R}^3$ flow matching** to transport Gaussian noise $x_0$ along a learned velocity field $v_\theta(x_t, t)$ to realistic IDP backbone ensembles $x_1$:

$$
\frac{\mathrm{d}x_t}{\mathrm{d}t} = v_\theta(x_t, t, \mathbf{h}_{\mathrm{ESM2}}), \quad t \in [0, 1]
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch`, `torch_geometric`, `esm`, `hydra`, `omegaconf`, `pandas`, `tqdm`).
- **Model weights**: `IDPFold2_ema_0.999_260114.pth` (Zenodo DOI `10.5281/zenodo.18239595`).
- **Key env vars**: `TOOL_PREFIX`.

## Quickstart

### Python (`zyme_tools`)

```python
from zyme_tools import run_tool

result = run_tool("idpfold2", {"sequence": "MASDGGQGPQGG", "name": "idp_demo", "nsamples": 2, "device": "cpu", "seed": 42})
print(result)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run idpfold2 --args '{"sequence": "MASDGGQGPQGG", "name": "idp_demo", "nsamples": 2, "device": "cpu", "seed": 42}'
```

### Standalone `api.py`

```python
from api import run

result = run(**{"sequence": "MASDGGQGPQGG", "name": "idp_demo", "nsamples": 2, "device": "cpu", "seed": 42})
print(result)
```

See [`example.ipynb`](example.ipynb) for an executable walkthrough including PyMOL structure visualization.

## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string` | Yes | — | Amino-acid sequence using the 20 standard residues (separate chains with ':' when load_multimer is true). |
| `name` | `string` | No | `query` | Case identifier used for the temporary FASTA/CSV entry and output PDB filename. |
| `nsamples` | `integer` | No | `2` | Number of conformational models to sample. |
| `max_batch_length` | `integer` | No | `2200` | Maximum total residue count per inference batch. |
| `load_multimer` | `boolean` | No | `False` | Set true to treat ':'-delimited chains in sequence as a multimer. |
| `device` | `string (cpu, auto, cuda)` | No | `cpu` | Compute device. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `seed` | `integer` | No | `42` | Random seed passed to IDPFold2 inference. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `model` | `const (IDPFold2 (int8-restored.pth))` |  |
| `inference_executed` | `const (True)` |  |
| `device` | `string` |  |
| `name` | `string` |  |
| `sequence_length` | `integer` |  |
| `num_models` | `integer` |  |
| `ca_atom_count` | `integer` |  |
| `pdb` | `string` |  |

## Limitations & Troubleshooting

- Requires `torch`, `torch_geometric`, `esm`, and downloaded Zenodo weights (`IDPFold2_ema_0.999_260114.pth`).
- Large `nsamples` on long sequences should be run on CUDA GPUs.

## Sources, License, and Citation

### Sources

```yaml
repository: https://github.com/Junjie-Zhu/IDPFold2
commit: c1b6b2c1a62899e38ded98a49d47e3ae59f5d81a
weights_doi: https://doi.org/10.5281/zenodo.18239595
weights_file: IDPFold2_ema_0.999_260114.pth
```

### License

```yaml
spdx: MIT
name: MIT License
url: https://github.com/Junjie-Zhu/IDPFold2/blob/c1b6b2c1a62899e38ded98a49d47e3ae59f5d81a/LICENSE
notes: Model weights are distributed separately on Zenodo (DOI 10.5281/zenodo.18239595).
```

### Citation

```bibtex
@misc{idpfold2_2026,
  author       = {Zhu, Junjie and others},
  title        = {IDPFold2: Conformational ensemble generation for intrinsically disordered proteins via flow matching},
  year         = {2026},
  howpublished = {\url{https://github.com/Junjie-Zhu/IDPFold2}},
  note         = {Model weights: Zenodo DOI 10.5281/zenodo.18239595}
}
```
