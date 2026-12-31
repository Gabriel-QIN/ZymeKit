# Boltz-2

![Boltz-2 Banner](assets/banner.jpg)

**Boltz-2** is an MIT-licensed biomolecular foundation model for predicting all-atom three-dimensional structures of proteins, nucleic acids, and small-molecule ligands alongside binding-affinity estimation. Its combination of competitive co-folding accuracy, fast diffusion sampling, and permissive open-source licensing makes it well suited for both academic and commercial structural modeling.

Boltz-2 encodes biomolecular assemblies through a Pairformer trunk coupled to an all-atom diffusion structure module trained on experimental and distilled complex structures, with optional binding-affinity supervision heads. Drawing multiple diffusion trajectories exposes conformational variability in flexible loops and binding pockets, while 64-bin Predicted Distance Error (PDE) logits are converted to expected pairwise distance errors over bins $d_k \in [0, 32]\,\text{\AA}$ together with maximum matrix asymmetry:

$$
\mathrm{PDE}_{ij} = \sum_{k=1}^{64} \mathrm{softmax}(z_{ij})_k \, d_k, \quad \Delta_{\mathrm{asym}} = \max_{i,j} \lvert \mathrm{PDE}_{ij} - \mathrm{PDE}_{ji} \rvert
$$

In enzyme discovery and engineering, Boltz-2 is used to co-fold enzyme–substrate, cofactor, and inhibitor complexes under an MIT license, sample multiple diffusion conformers to examine active-site pocket flexibility, and evaluate pairwise structural uncertainty across engineered variants.

**In ZymeKit:** This wrapper runs `boltz predict` with `operation="predict"` from a Boltz YAML/JSON `input_yaml`, single `sequence`, or `sequences` list (supporting `boltz2` and `boltz1`, configurable `recycling_steps`, `sampling_steps`, `diffusion_samples`, and `mmcif` or `pdb` output) to return structure and confidence files, or aggregates saved `(T, T, 64)` `pde_logits` tensors into `mean_pde_a`, `max_asymmetry_a`, and `ordered_pairs` with `operation="pde"`.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `torch` and `boltz`).
- **Model weights**: Cached under `$BOLTZ_CACHE` (auto-downloaded on first run when online).
- **Key env vars**: `BOLTZ_CACHE`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run boltz2 --example
python zymekit.py run boltz2 --file tools/structure_analysis/structure_prediction/boltz2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/boltz2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string (predict, pde)` | No | `predict` | Run full structure prediction ('predict') or aggregate saved PDE logits ('pde'). |
| `input_yaml` | `string` | No | — | Path to a Boltz YAML/JSON input file for structure prediction. |
| `sequence` | `string` | No | — | Single protein amino acid sequence to fold as chain A. |
| `sequences` | `array` | No | — | List of Boltz sequence entries (protein, ligand, etc.). |
| `out_dir` | `string` | No | — | Directory where Boltz writes prediction outputs. Uses a temp directory if omitted. |
| `cache_dir` | `string` | No | — | Boltz model/reference cache directory. Defaults to $BOLTZ_CACHE. |
| `model` | `string (boltz1, boltz2)` | No | `boltz2` | Model version passed to boltz predict. |
| `recycling_steps` | `integer` | No | `3` |  |
| `sampling_steps` | `integer` | No | `200` |  |
| `diffusion_samples` | `integer` | No | `1` |  |
| `output_format` | `string (mmcif, pdb)` | No | `mmcif` |  |
| `seed` | `integer` | No | `42` |  |
| `num_workers` | `integer` | No | `0` |  |
| `no_kernels` | `boolean` | No | `True` |  |
| `override` | `boolean` | No | `False` |  |
| `msa` | `string` | No | `empty` | MSA setting when building a single-chain YAML from sequence. |
| `pde_logits` | `array` | No | — |  |
| `include_diagonal` | `boolean` | No | `False` |  |
| `device` | `string (cpu, cuda, auto)` | No | `auto` | Device for inference. Auto prefers visible CUDA. Explicit cuda requires an available GPU. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `device` | `string` |  |
| `accelerator` | `string` |  |
| `model` | `string` |  |
| `input_path` | `string` |  |
| `out_dir` | `string` |  |
| `structure_files` | `array` |  |
| `confidence_files` | `array` |  |
| `confidence` | `object / null` |  |
| `command` | `array` |  |
| `tokens` | `integer` |  |
| `ordered_pairs` | `integer` |  |
| `mean_pde_a` | `number` |  |
| `max_asymmetry_a` | `number` |  |
| `include_diagonal` | `boolean` |  |

## Limitations & Troubleshooting

- Requires `torch` and the `boltz` CLI; missing `torch` causes `ModuleNotFoundError`.
- CPU inference is supported for testing but GPU is strongly recommended for `sampling_steps=200`.
- Single-sequence mode uses `msa='empty'`; provide precomputed MSAs in YAML for higher accuracy.

## Sources & Citation

**Source**:
- https://github.com/jwohlwend/boltz
- https://doi.org/10.1101/2025.06.14.659707

**License**: MIT

**Citation**:
```bibtex
@article{passaro2025boltz2,
  author = {Passaro, Saro and Corso, Gabriele and Wohlwend, Jeremy and Reveiz, Mateo and Thaler, Stephan and Somnath, Vignesh Ram and Getz, Noah and Portnoi, Tally and Roy, Julien and Stark, Hannes and Kwabi-Addo, David and Beaini, Dominique and Jaakkola, Tommi and Barzilay, Regina},
  title = {{Boltz-2}: Towards Accurate and Efficient Binding Affinity Prediction},
  journal = {bioRxiv},
  year = {2025},
  doi = {10.1101/2025.06.14.659707}
}
```
