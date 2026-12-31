# AlphaFold 2

![AlphaFold 2 Banner](assets/banner.jpg)

**AlphaFold 2** is a deep-learning system for predicting accurate three-dimensional structures of monomeric and multimeric proteins directly from amino acid sequences. By achieving atomic-level backbone accuracy paired with well-calibrated per-residue and interface confidence metrics (pLDDT, pTM, and ipTM), it addresses structural modeling for proteins that lack experimental crystal or cryo-EM structures.

AlphaFold 2 processes co-evolutionary signals from a multiple sequence alignment (MSA) together with pairwise inter-residue representations (and optional structural templates) in an iterative Evoformer trunk. Those representations feed an $SE(3)$-equivariant Invariant Point Attention (IPA) structure module that predicts 3D residue frames and side-chain torsion angles with coordinate recycling. Per-residue pLDDT confidence is computed as the expected value of 50-bin softmax logits over bin centers $b_k \in [0, 100]$:

$$
\mathrm{pLDDT}_i = \sum_{k=1}^{50} \mathrm{softmax}(z_i)_k \, b_k, \quad b_k = \frac{100(k - 0.5)}{50}
$$

In enzyme discovery and engineering, AlphaFold 2 is widely used to model uncharacterized monomeric and multimeric enzymes, screen designed variants and point mutants for structural integrity, and evaluate domain and interface confidence prior to docking, pocket detection, or mutagenesis.

**In ZymeKit:** This wrapper executes local ColabFold (`colabfold_batch`) with `operation="predict"` on an amino acid sequence (`:`-separated for multimers) or FASTA/A3M/CSV/TSV file to write ranked PDB structures and confidence metrics (`top_mean_plddt`, `top_ptm`, `top_iptm`), or reduces saved 50-bin `lddt_logits` into per-residue and summary pLDDT statistics with `operation="plddt"`. Both operations support `cpu`, `cuda`, and `auto` device selection.

## Installation & Model Weights

- **Check environment**: `./install.sh --check` (expects `alphafold` / `colabfold_batch` and `numpy` or `jax`).
- **Model weights**: `/path/to/local_env` (`params/params_model_*.npz`).
- **Key env vars**: `COLABFOLD_DATA_DIR`, `CUDA_VISIBLE_DEVICES` (cleared when `device='cpu'`).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run alphafold2 --example
python zymekit.py run alphafold2 --file tools/structure_analysis/structure_prediction/alphafold2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_prediction/alphafold2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

### Inputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string (predict, plddt)` | No | `predict` | Operation to run: 'predict' for real colabfold_batch structure prediction, or 'plddt' to reduce saved pLDDT logits. |
| `sequence` | `string` | No | — | Amino acid sequence for structure prediction (use ':' between chains for multimers). |
| `fasta_path` | `string` | No | — | Path to an input FASTA, A3M, CSV, or TSV file for colabfold_batch. |
| `output_dir` | `string` | No | — | Directory to write predicted PDB and score files. Defaults to a new temporary directory. |
| `name` | `string` | No | `query` | Job name used as the FASTA header when sequence is provided. |
| `data_dir` | `string` | No | — | ColabFold data directory containing params/params_model_*.npz. |
| `msa_mode` | `string (mmseqs2_uniref_env, mmseqs2_uniref, single_sequence)` | No | `single_sequence` |  |
| `model_type` | `string (auto, alphafold2, alphafold2_ptm, alphafold2_multimer_v1, alphafold2_multimer_v2, alphafold2_multimer_v3, deepfold_v1)` | No | `auto` |  |
| `num_models` | `integer` | No | `1` |  |
| `num_recycle` | `integer` | No | `1` |  |
| `num_seeds` | `integer` | No | `1` |  |
| `random_seed` | `integer` | No | `0` |  |
| `rank` | `string (auto, plddt, ptm, iptm, multimer)` | No | `auto` |  |
| `amber` | `boolean` | No | `False` |  |
| `use_gpu_relax` | `boolean` | No | `False` |  |
| `templates` | `boolean` | No | `False` |  |
| `overwrite` | `boolean` | No | `False` |  |
| `timeout_seconds` | `integer` | No | `1800` |  |
| `lddt_logits` | `array` | No | — |  |
| `cutoff` | `number` | No | `70.0` |  |
| `device` | `string (cpu, cuda, auto)` | No | `auto` | Device preference. For plddt, cpu uses NumPy and cuda uses JAX. For predict, cpu sets CUDA_VISIBLE_DEVICES=''. |

### Outputs

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `backend` | `string` |  |
| `device` | `string` |  |
| `data_dir` | `string` |  |
| `msa_mode` | `string` |  |
| `model_type` | `string` |  |
| `num_models` | `integer` |  |
| `num_recycle` | `integer` |  |
| `output_dir` | `string` |  |
| `pdb_files` | `array` |  |
| `top_pdb` | `string` |  |
| `scores_files` | `array` |  |
| `top_mean_plddt` | `number / null` |  |
| `top_ptm` | `number / null` |  |
| `top_iptm` | `number / null` |  |
| `command` | `array` |  |
| `residues` | `integer` |  |
| `mean_plddt` | `number` |  |
| `median_plddt` | `number` |  |
| `cutoff` | `number` |  |
| `at_or_above` | `integer` |  |

## Limitations & Troubleshooting

- Full `predict` requires a local `colabfold_batch` executable and downloaded ColabFold weights (`params_model_*.npz`).
- `msa_mode='mmseqs2_uniref_env'` requires network access to the ColabFold MSA server; use `single_sequence` for offline runs.
- If `ModuleNotFoundError: No module named 'alphafold'` occurs, run inside the dedicated AlphaFold2/ColabFold environment.

## Sources & Citation

**Source**:
- https://github.com/google-deepmind/alphafold
- https://doi.org/10.1038/s41586-021-03819-2

**License**: Apache-2.0

**Citation**:
```bibtex
@article{jumper2021alphafold,
  author = {Jumper, John and Evans, Richard and Pritzel, Alexander and Green, Tim and Figurnov, Michael and Ronneberger, Olaf and Tunyasuvunakool, Kathryn and Bates, Russ and {\v{Z}}{\'\i}dek, Augustin and Potapenko, Anna and others},
  title = {Highly accurate protein structure prediction with {AlphaFold}},
  journal = {Nature},
  year = {2021},
  volume = {596},
  number = {7873},
  pages = {583--589},
  doi = {10.1038/s41586-021-03819-2}
}
```
