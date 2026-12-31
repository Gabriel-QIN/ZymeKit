# AmberTools

![AmberTools Banner](assets/banner.jpg)

**AmberTools** is a comprehensive suite of biomolecular simulation and force-field parameterization programs designed to prepare small-molecule ligands, cofactors, and non-standard residues for molecular dynamics, free-energy calculations, and docking workflows.

For organic ligands, AmberTools uses `antechamber` to perceive bond orders and chemical environments, assign General AMBER Force Field (`GAFF` or `GAFF2`) atom types, and compute partial atomic charges via the AM1-BCC semi-empirical bond-charge-correction scheme (`sqm` + `am1bcc`) or empirical Gasteiger electronegativity equalization (`gas`). Missing bonded terms are then populated by `parmchk2` into a `.frcmod` force-field modification file, and `tleap` assembles complete AMBER topology (`prmtop`) and coordinate (`inpcrd`) files:

$$q_i^{\text{AM1-BCC}} = q_i^{\text{AM1}} + \sum_{j \in \text{bonds}(i)} B_{ij}$$

In enzyme discovery and engineering, AmberTools is routinely used to parameterize substrates, transition-state analogs, inhibitors, and cofactors so enzyme–ligand complexes can be simulated with OpenMM, AMBER, or GROMACS and evaluated by MM/PBSA or MM/GBSA binding-energy workflows.

**In ZymeKit:** This wrapper executes CPU-only small-molecule parameterization using `antechamber`, `parmchk2`, and optional `tleap` from an input structure file (`.mol2`, `.sdf`, `.mol`, `.pdb`) or inline SMILES/MOL2/SDF/PDB text, returning assigned GAFF2/GAFF atom types, per-atom partial charges, `.mol2` and `.frcmod` contents, and optional saved topology artifacts (`prmtop`, `inpcrd`).

## Installation & Model Weights

This toolkit requires no neural-network weights; it wraps compiled AmberTools binaries (`antechamber`, `parmchk2`, `tleap`, and `sqm`) installed on `PATH` or alongside the selected Conda Python interpreter.

```bash
# Check an existing environment containing ambertools
PYTHON_BIN=/path/to/env/bin/python ./install.sh --check
```

To install AmberTools into a Conda prefix:

```bash
TOOL_PREFIX=/path/to/env ./install.sh
```

**Environment variables**:

- `AMBERTOOLS_ANTECHAMBER`, `AMBERTOOLS_PARMCHK2`, `AMBERTOOLS_TLEAP`: optional explicit paths overriding `PATH` lookup.
- `TOOL_PREFIX`: target Conda prefix for `./install.sh`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify ambertools
python zymekit.py run ambertools --example
python zymekit.py run ambertools --file tools/molecular_modeling/ligand_parameterization_and_electrostatics/ambertools/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/ligand_parameterization_and_electrostatics/ambertools
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `input_path` | `string \| null` | No | `null` | Path to `.mol2`, `.sdf`, `.mol`, or `.pdb` ligand file (one source required). |
| `smiles` | `string \| null` | No | `null` | Inline SMILES string (uses `obabel` or RDKit for 3D generation). |
| `mol2` | `string \| null` | No | `null` | Inline SYBYL MOL2 ligand text. |
| `sdf` | `string \| null` | No | `null` | Inline MDL SDF/MOL ligand text. |
| `pdb` | `string \| null` | No | `null` | Inline PDB ligand coordinate text. |
| `charge_method` | `string` | No | `"bcc"` | Partial charge method: `"bcc"` (AM1-BCC) or `"gas"` (Gasteiger). |
| `atom_type` | `string` | No | `"gaff2"` | Force-field atom typing family: `"gaff2"` or `"gaff"`. |
| `net_charge` | `integer` | No | `0` | Formal net integer charge in `[-10, 10]`. |
| `multiplicity` | `integer` | No | `1` | Spin multiplicity ($2S+1$) in `[1, 10]`. |
| `residue_name` | `string` | No | `"LIG"` | 1–3 alphanumeric residue identifier assigned in output files. |
| `run_tleap` | `boolean` | No | `true` | Assemble AMBER `prmtop` and `inpcrd` topology/coordinates with `tleap`. |
| `output_dir` | `string \| null` | No | `null` | Optional directory to save `.mol2`, `.frcmod`, `.prmtop`, and `.inpcrd`. |
| `timeout` | `integer` | No | `120` | Subprocess timeout in seconds (`[10, 600]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"parameterize"`. |
| `backend` | `string` | Always `"ambertools"`. |
| `tool_versions` | `object` | Detected `antechamber`, `parmchk2`, and `tleap` identifiers. |
| `charge_method` | `string` | Charge model used (`"bcc"` or `"gas"`). |
| `atom_type` | `string` | Force-field family used (`"gaff2"` or `"gaff"`). |
| `residue_name` | `string` | Assigned uppercase residue code. |
| `net_charge` | `integer` | Formal net molecular charge. |
| `multiplicity` | `integer` | Spin multiplicity used. |
| `atom_count` | `integer` | Number of atoms in parameterized ligand. |
| `bond_count` | `integer` | Number of bonds in parameterized ligand. |
| `total_partial_charge` | `number` | Sum of assigned partial charges. |
| `min_partial_charge` | `number` | Minimum atomic partial charge. |
| `max_partial_charge` | `number` | Maximum atomic partial charge. |
| `atom_types` | `array` | Sorted list of unique GAFF2/GAFF atom types assigned. |
| `atoms` | `array` | Per-atom coordinates, atom types, and partial charges. |
| `mol2_text` | `string` | Generated parameterized SYBYL MOL2 content. |
| `frcmod_text` | `string` | Generated `parmchk2` `.frcmod` parameter content. |
| `tleap_executed` | `boolean` | Whether `tleap` built `prmtop`/`inpcrd`. |
| `prmtop_bytes` | `integer \| null` | Byte size of generated `.prmtop` topology, or `null`. |
| `inpcrd_bytes` | `integer \| null` | Byte size of generated `.inpcrd` coordinates, or `null`. |
| `output_dir` | `string \| null` | Directory containing exported files, if requested. |
| `output_files` | `object` | Mapping of exported artifact paths (`mol2`, `frcmod`, `prmtop`, `inpcrd`). |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; AM1-BCC semi-empirical calculation scales roughly cubically with ligand size and completes in under 1 second for small fragments (`acetic_acid.mol2`) and a few seconds for drug-like ligands (~30–60 atoms).
- **3D input & explicit hydrogens**: `antechamber` requires valid 3D coordinates and explicit hydrogens for `.mol2`/`.sdf`/`.pdb` inputs. Use `smiles` with `obabel` or RDKit installed to automatically generate 3D protonated conformers.
- **Formal charge consistency**: Ensure `net_charge` matches the protonation state of the input structure (e.g., `0` for neutral acetic acid, `-1` for deprotonated acetate); mismatches cause `sqm` electron-count errors.

## Sources & Citation

**Source**:
- https://ambermd.org/AmberTools.php
- https://github.com/Amber-MD/ambertools-binary-build
- https://doi.org/10.1021/acs.jcim.3c01153

**License**: GPL-2.0-or-later / LGPL-2.1-or-later / BSD-3-Clause (mixed component licenses in AmberTools; `antechamber`, `sqm`, and `tleap` are GPL)

**Citation**:
```bibtex
@article{case2023ambertools,
  author = {Case, David A. and Aktulga, Hasan Metin and Belfon, Kellon and Cerutti, David S. and Cisneros, G. Andrés and Cruzeiro, Vinícius Wilian D. and Forouzesh, Negin and Giese, Timothy J. and Götz, Andreas W. and Gohlke, Holger and Izadi, Saeed and Kasavajhala, Koushik and Kaymak, Mehmet C. and King, Edward and Kurtzman, Tom and Lee, Tai-Sung and Li, Pengfei and Lin, Charles and Liu, Jian and Luchko, Tyler and Luo, Ray and Manathunga, Madushanka and Machado, Matias R. and Nguyen, Hai Minh and O'Hearn, Kurt A. and Onufriev, Alexey V. and Pan, Feng and Pantano, Sergio and Qi, Ruxi and Rahnamoun, Ali and Risheh, Ali and Schott-Verdugo, Stephan and Shajan, Akhil and Swails, Jason and Wang, Junmei and Wei, Haixin and Wu, Xiongwu and Wu, Yongxian and Zhang, Shi and Zhao, Shiji and Zhu, Qiang and Cheatham, Thomas E., III and Roe, Daniel R. and Roitberg, Adrian and Simmerling, Carlos and York, Darrin M. and Nagan, Maria C. and Merz, Kenneth M., Jr.},
  title = {AmberTools},
  journal = {Journal of Chemical Information and Modeling},
  volume = {63},
  number = {20},
  pages = {6183--6191},
  year = {2023},
  doi = {10.1021/acs.jcim.3c01153}
}
```
