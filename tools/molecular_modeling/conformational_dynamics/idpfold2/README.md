# IDPFold2

Generates conformational ensembles of intrinsically disordered proteins (IDPs) and multimers from sequence using $\mathbb{R}^3$ flow matching with an AF3-style ProteinTransformer and ESM-2 embeddings.

## What It Does

IDPFold2 is a generative conformational ensemble model designed for intrinsically disordered proteins (IDPs), disordered linkers, and disordered multimers—regions that resist single-structure prediction because they populate broad, dynamic ensembles in solution. By pairing protein language model representations with $\mathbb{R}^3$ flow matching, it rapidly samples realistic backbone ensembles directly from sequence without requiring expensive enhanced-sampling molecular dynamics.

In ZymeKit, the standalone API accepts an amino-acid `sequence` (`:`-separated for multimers when `load_multimer=true`), `name`, `nsamples`, `max_batch_length`, `device`, and `seed`. It returns a multi-model PDB ensemble string (`pdb`) along with `sequence_length`, `num_models`, `ca_atom_count`, and resolved `device`.

**Scientific use cases:**
- Sampling diverse conformational ensembles of intrinsically disordered regions (IDRs) and flexible enzyme linkers.
- Generating initial starting structures for disordered enzyme tails or fuzzy complexes prior to MD simulation.
- Modeling disordered multimeric assemblies using `load_multimer=true`.

## How It Works

IDPFold2 combines **ESM-2** sequence embeddings with an AlphaFold-3-style **ProteinTransformer** trained via **$\mathbb{R}^3$ flow matching**. Rather than simulating equilibrium trajectories step by step, the model integrates a learned velocity field $v_\theta(x_t, t, \mathbf{h}_{\mathrm{ESM2}})$ that transports Gaussian noise $x_0$ to realistic IDP backbone coordinates $x_1$:

$$
\frac{\mathrm{d}x_t}{\mathrm{d}t} = v_\theta(x_t, t, \mathbf{h}_{\mathrm{ESM2}}), \quad t \in [0, 1]
$$

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch`, `torch_geometric`, `esm`, `hydra`, `omegaconf`, `pandas`, `tqdm`).
- **Model weights**: `IDPFold2_ema_0.999_260114.pth` (Zenodo DOI `10.5281/zenodo.18239595`).
- **Key env vars**: `TOOL_PREFIX`.

## Quickstart

### Python (`zymekit`)

```python
from zymekit import run_tool

result = run_tool("idpfold2", {"sequence": "MASDGGQGPQGG", "name": "idp_demo", "nsamples": 2, "device": "cpu", "seed": 42})
print(result)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run idpfold2 --args '{"sequence": "MASDGGQGPQGG", "name": "idp_demo", "nsamples": 2, "device": "cpu", "seed": 42}'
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
