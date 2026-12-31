# PLACER

![PLACER Banner](assets/banner.jpg)

**PLACER** (Protein-Ligand Atomistic Conformational Ensemble Resolver) is an equivariant graph neural network from the Baker Lab that generates all-atom conformational ensembles of small-molecule ligands and surrounding protein active-site side chains.

Given a protein-ligand complex (or apo active site with a target crop residue), PLACER corrupts ligand and side-chain atom positions and iteratively denoises them using an SE(3)-equivariant architecture. Generating multiple stochastic samples (`nsamples`) quantifies conformational heterogeneity, predicted ligand RMSD (`prmsd`), `plddt`, and `plddt_pde`.

In de novo enzyme design and biocatalyst engineering, PLACER serves as a rapid all-atom preorganization filter to verify whether designed catalytic side chains and bound substrates/cofactors adopt tight, catalytically competent geometries.

**In ZymeKit:** Executes local `run_PLACER.py` GPU inference via `api.py` and `schema.json` using the checkpoint in `PLACER_HOME`, returning ranked ensemble PDB files and parsed CSV score tables.

## Installation & Model Weights

```bash
./install.sh
PLACER_HOME=/path/to/PLACER/repo PLACER_ENV=/path/to/env ./install.sh --check
```

The upstream `baker-laboratory/PLACER` repository ships with `weights/PLACER_model_1.pt`. Set `PLACER_HOME` (or `PLACER_DATA`) to the repository root.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify placer
python zymekit.py run placer --example
python zymekit.py run placer --file tools/protein_engineering/protein_design/placer/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/protein_engineering/protein_design/placer
CUDA_VISIBLE_DEVICES=0 PLACER_HOME=/path/to/PLACER/repo python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `input_pdb` | `string` | Conditional | `null` | Input PDB or RCSB mmCIF structure file. |
| `input_dir` | `string` | Conditional | `null` | Directory of PDB/mmCIF files for batch scoring. |
| `out_dir` | `string` | No | `null` | Output directory for ensemble PDB models and score CSV. |
| `nsamples` | `integer` | No | `10` | Number of stochastic ensemble samples to generate. |
| `predict_ligand` | `array<string>` | No | `null` | Specific ligand ID(s) to predict (others fixed). |
| `fixed_ligand` | `array<string>` | No | `null` | Specific ligand ID(s) to hold fixed. |
| `predict_multi` | `boolean` | No | `false` | Predict and score multiple ligands simultaneously. |
| `target_res` | `string` | No | `null` | Protein residue crop center (`<chain-resno>`). |
| `ligand_file` | `array<string>` | No | `null` | Custom ligand chemistry definitions (`<RESNAME>:<path.mol2/sdf>`). |
| `rerank` | `string` | No | `"prmsd"` | Ranking metric (`"prmsd"`, `"plddt"`, or `"plddt_pde"`). |
| `device` | `string` | No | `"auto"` | Compute device (`"cuda"` or `"auto"`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"predict"`. |
| `out_dir` | `string` | Output directory path. |
| `n_scores` | `integer` | Number of scored ensemble samples. |
| `csv_files` | `array<string>` | Generated score CSV file paths. |
| `pdb_files` | `array<string>` | Generated multi-model ensemble PDB file paths. |
| `scores` | `array<object>` | Parsed per-sample score rows from the CSV. |

## Limitations & Troubleshooting

- Requires a CUDA GPU with PyTorch 2.3+, DGL, OpenBabel, and `se3-transformer`.
- Non-standard ligands not present in the PDB Chemical Component Dictionary require `--ligand_file` (`<RESNAME>:<path.mol2/sdf>`).

## Sources & Citation

**Source**:
- https://github.com/baker-laboratory/PLACER
- https://doi.org/10.1101/2024.09.25.614868

**License**: MIT

**Citation**:
```bibtex
@article{anischenko2024placer,
  title = {Modeling protein-small molecule conformational ensembles with PLACER},
  author = {Anischenko, Ivan and Kalvet, Indrek and Krishna, Rohith and Baker, David},
  journal = {bioRxiv},
  year = {2024},
  doi = {10.1101/2024.09.25.614868}
}
```
