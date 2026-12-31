# Chai-1

![Chai-1 Banner](assets/banner.jpg)

**Chai-1** is a multi-modal foundation model for unified all-atom biomolecular structure prediction of proteins, small-molecule ligands, DNA, RNA, and glycans.

Chai-1 predicts 3D atomic coordinates directly from sequences, SMILES strings, and optional experimental restraints using a pairformer trunk coupled to an all-atom diffusion module, with built-in ESM2 single-sequence embeddings for MSA-free folding and confidence heads reporting pTM, ipTM, and aggregate ranking scores.

In enzyme engineering and biocatalysis, Chai-1 enables rapid all-atom co-folding of enzyme-substrate, enzyme-cofactor, and de novo enzyme complexes to evaluate binding pose geometry and active-site preorganization.

**In ZymeKit:** Executes local `chai-lab fold` GPU inference via `api.py` and `schema.json` using pre-downloaded weights from `CHAI_DOWNLOADS_DIR`, returning predicted mmCIF paths and parsed confidence metrics.

## Installation & Model Weights

```bash
./install.sh
CHAI_DOWNLOADS_DIR=/path/to/chai-lab ./install.sh --check
```

Set `CHAI_DOWNLOADS_DIR` (or `CHAI1_DATA`) to the directory containing `conformers_v1.apkl`, `models_v2/*.pt`, and `esm/traced_sdpa_esm2_t36_3B_UR50D_fp16.pt`.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify chai1
python zymekit.py run chai1 --example
python zymekit.py run chai1 --file tools/structure_analysis/structure_prediction/chai1/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/structure_analysis/structure_prediction/chai1
CUDA_VISIBLE_DEVICES=0 CHAI_DOWNLOADS_DIR=/path/to/chai-lab python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `fasta_file` | `string` | Conditional | `null` | Path to a Chai-1 formatted FASTA file. |
| `entities` | `array<object>` | Conditional | `null` | List of entity objects (`type`, `name`, `sequence`). |
| `sequence` | `string` | Conditional | `null` | Convenience single protein amino acid sequence. |
| `ligand_smiles` | `string` | No | `null` | Optional small-molecule ligand SMILES co-folded with `sequence`. |
| `out_dir` | `string` | No | `null` | Output directory for predicted mmCIF structures and score `.npz` files. |
| `downloads_dir` | `string` | No | `null` | Override for `CHAI_DOWNLOADS_DIR`. |
| `use_esm_embeddings` | `boolean` | No | `true` | Enable ESM2 embeddings for single-sequence folding. |
| `use_msa_server` | `boolean` | No | `false` | Enable remote ColabFold MSA server lookup. |
| `num_trunk_recycles` | `integer` | No | `3` | Number of trunk recycles. |
| `num_diffn_timesteps` | `integer` | No | `200` | Number of diffusion denoising steps. |
| `num_diffn_samples` | `integer` | No | `5` | Number of diffusion structure samples. |
| `seed` | `integer` | No | `42` | Random seed. |
| `device` | `string` | No | `"auto"` | CUDA device (e.g. `"cuda:0"`). |
| `low_memory` | `boolean` | No | `true` | Enable low-memory inference mode. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"fold"`. |
| `input_fasta` | `string` | Path to the FASTA file passed to `chai-lab fold`. |
| `out_dir` | `string` | Directory containing predicted mmCIF files and score archives. |
| `n_structures` | `integer` | Number of generated `.cif` structures. |
| `structure_files` | `array<string>` | Sorted paths to `pred.model_idx_*.cif` files. |
| `scores` | `array<object>` | Parsed confidence scores (`aggregate_score`, `ptm`, `iptm`, `has_inter_chain_clashes`). |

## Limitations & Troubleshooting

- Requires a CUDA-capable GPU (CPU-only execution is rejected).
- Ensure `CHAI_DOWNLOADS_DIR` points to a local directory containing the model weights so offline inference succeeds without network downloads.

## Sources & Citation

**Source**:
- https://github.com/chaidiscovery/chai-lab
- https://doi.org/10.1101/2024.10.10.615955

**License**: Apache-2.0

**Citation**:
```bibtex
@article{chai2024chai1,
  title = {Chai-1: Decoding the molecular interactions of life},
  author = {Chai Discovery team and Boitreaud, Jacques and Dent, Jack and McPartlon, Matthew and Meier, Joshua and Reis, Vinicius and Rogozhnikov, Alex and Wu, Kevin},
  journal = {bioRxiv},
  year = {2024},
  doi = {10.1101/2024.10.10.615955}
}
```
