# RFdiffusionAA

![RFdiffusionAA Banner](assets/banner.jpg)

**RFdiffusionAA** (RoseTTAFold Diffusion All-Atom) is a generative all-atom diffusion model from the Baker Lab for de novo design of small-molecule binding proteins and enzyme scaffolds around arbitrary ligands, cofactors, and catalytic motifs.

Built on the RoseTTAFold All-Atom (RFAA) architecture, RFdiffusionAA represents protein residues as rigid backbone frames while explicitly modeling non-protein atoms (small-molecule ligands, metals, nucleic acids) as an atomic graph. Starting from random Gaussian noise around the target ligand and optional fixed catalytic motif residues, it iteratively denoises 3D protein backbones via SE(3)-equivariant attention.

In de novo enzyme design, RFdiffusionAA generates complementary binding pockets and active-site scaffolds around transition-state analogs or substrates, which are then paired with LigandMPNN for sequence design and Chai-1/Boltz-2/PLACER for structural validation.

**In ZymeKit:** Executes local `run_inference.py` GPU diffusion via `api.py` and `schema.json` using `RFDiffusionAA_paper_weights.pt`, returning designed backbone PDBs and reverse-diffusion trajectory files.

## Installation & Model Weights

```bash
./install.sh
RFDIFFUSION_AA_HOME=/path/to/RFdiffusionAA/repo RFDIFFUSION_AA_WEIGHTS=/path/to/RFDiffusionAA_paper_weights.pt ./install.sh --check
```

Download `RFDiffusionAA_paper_weights.pt` from `http://files.ipd.uw.edu/pub/RF-All-Atom/weights/RFDiffusionAA_paper_weights.pt` and set `RFDIFFUSION_AA_HOME` and `RFDIFFUSION_AA_WEIGHTS`.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify rfdiffusion_aa
python zymekit.py run rfdiffusion_aa --example
python zymekit.py run rfdiffusion_aa --file tools/protein_engineering/protein_design/rfdiffusion_aa/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/protein_engineering/protein_design/rfdiffusion_aa
CUDA_VISIBLE_DEVICES=0 RFDIFFUSION_AA_HOME=/path/to/repo RFDIFFUSION_AA_WEIGHTS=/path/to/RFDiffusionAA_paper_weights.pt python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `input_pdb` | `string` | Yes | — | Input PDB containing target ligand and optional protein motif. |
| `contigs` | `array<string> \| string` | No | `["100-100"]` | Contig map defining designed segments and fixed motif residues. |
| `ligand` | `string` | No | `null` | Three-letter HETATM ligand residue name in `input_pdb`. |
| `num_designs` | `integer` | No | `1` | Number of backbone designs to generate. |
| `design_startnum` | `integer` | No | `0` | Starting design index (also seeds deterministic mode). |
| `diffuser_T` | `integer` | No | `100` | Number of reverse-diffusion denoising steps. |
| `length` | `string` | No | `null` | Optional total scaffold length constraint (e.g. `"150-150"`). |
| `deterministic` | `boolean` | No | `true` | Seed RNGs for reproducible generation. |
| `out_dir` | `string` | No | `null` | Output directory for designed PDBs and trajectories. |
| `device` | `string` | No | `"auto"` | Compute device (`"cuda"` or `"auto"`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"design"`. |
| `out_dir` | `string` | Output directory path. |
| `n_designs` | `integer` | Number of generated design PDB files. |
| `design_pdbs` | `array<string>` | Paths to final designed backbone PDB structures. |
| `trajectory_pdbs` | `array<string>` | Paths to intermediate denoising trajectory PDBs. |

## Limitations & Troubleshooting

- Requires a CUDA GPU with PyTorch 2.3+, DGL, `se3-transformer`, OpenBabel, and Hydra.
- Output sequences on designed segments are poly-glycine/placeholder backbones; pair with LigandMPNN or ProteinMPNN for sequence design.

## Sources & Citation

**Source**:
- https://github.com/baker-laboratory/rf_diffusion_all_atom
- https://doi.org/10.1126/science.adl2528

**License**: BSD-3-Clause

**Citation**:
```bibtex
@article{krishna2024rfdiffusionaa,
  title = {Generalized biomolecular modeling and design with RoseTTAFold All-Atom},
  author = {Krishna, Rohith and Wang, Jue and Ahern, Woody and Sturmfels, Pascal and Venkatesh, Preetham and Kalvet, Indrek and Lee, Gyu Rie and Morey-Burrows, Felix S and Anishchenko, Ivan and Humphreys, Ian R and others},
  journal = {Science},
  volume = {384},
  number = {6693},
  pages = {eadl2528},
  year = {2024},
  doi = {10.1126/science.adl2528}
}
```
