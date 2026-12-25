# OpenFF Toolkit

![OpenFF Toolkit Banner](assets/banner.jpg)

**OpenFF Toolkit** is an open-source small-molecule force-field parameterization engine built around the SMIRNOFF (SMIRKS Native Open Force Field) specification. Unlike legacy atom-type-based force fields, SMIRNOFF assigns bonded and nonbonded parameters directly via chemical SMIRKS substructure patterns, enabling consistent parameterization across diverse organic substrates, cofactors, and drug-like ligands.

Using the OpenFF Sage (`openff-2.x`) force-field family together with OpenFF Interchange, the toolkit perceives molecular valence, assigns AM1-BCC or Gasteiger partial atomic charges $q_i$, maps bond, angle, torsion, improper, and Lennard-Jones terms, and constructs an energy-evaluated molecular mechanics system:

$$U(\mathbf{r}) = \sum_{\text{bonds}} k_b (r - r_0)^2 + \sum_{\text{angles}} k_\theta (\theta - \theta_0)^2 + \sum_{\text{torsions}} \sum_n k_{\phi,n}[1 + \cos(n\phi - \delta_n)] + \sum_{i<j} \left( 4\varepsilon_{ij}\left[\left(\frac{\sigma_{ij}}{r_{ij}}\right)^{12} - \left(\frac{\sigma_{ij}}{r_{ij}}\right)^6\right] + \frac{q_i q_j}{4\pi\varepsilon_0 r_{ij}} \right)$$

The resulting `Interchange` object can be exported directly to OpenMM `System` XML as well as AMBER (`prmtop`/`inpcrd`) and GROMACS (`gro`/`top`) simulation files.

In enzyme discovery and engineering, OpenFF Toolkit is used to parameterize non-standard substrates, covalent/non-covalent inhibitors, and organic cofactors so enzyme–ligand complexes can be simulated with OpenMM or GROMACS and analyzed for active-site binding stability.

**In ZymeKit:** This wrapper executes offline OpenFF Sage parameterization from inline SMILES, inline SDF/MOL text, or a local SDF file (such as [`examples/aspirin.sdf`](examples/aspirin.sdf)), assigns `am1bcc` or `gasteiger` partial charges, builds an OpenFF Interchange and OpenMM `System`, validates its potential energy on the OpenMM `Reference` platform, and optionally exports OpenMM XML, AMBER, and GROMACS artifacts.

## Installation & Model Weights

This toolkit loads SMIRNOFF `.offxml` force fields locally from the `openff-forcefields` package without network access and uses AmberTools (`antechamber`/`sqm`) for `am1bcc` charges or RDKit for `gasteiger` charges.

```bash
# Check an existing OpenFF environment
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check
```

To create a dedicated Conda environment:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

**Environment variables**:

- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.
- `PYTHON_BIN`: Python interpreter used by `install.sh --check`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify openff
python zymekit.py run openff --example
python zymekit.py run openff --file tools/molecular_modeling/ligand_parameterization_and_electrostatics/openff/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["force_field"], result["n_atoms"], result["openmm_system_validated"])
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/ligand_parameterization_and_electrostatics/openff
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `smiles` | `string \| null` | No | `null` | Inline ligand SMILES string (3D conformer generated via RDKit ETKDGv3). |
| `sdf` | `string \| null` | No | `null` | Inline 3D MDL SDF/MOL ligand text. |
| `input_path` | `string \| null` | No | `null` | Path to an input `.sdf` or `.mol` file relative to cwd or toolkit directory. |
| `force_field` | `string` | No | `"openff-2.2.0.offxml"` | SMIRNOFF Sage `.offxml` force-field name from `openff-forcefields`. |
| `charge_method` | `string` | No | `"am1bcc"` | Partial charge method: `"am1bcc"` or `"gasteiger"`. |
| `export_openmm_xml` | `boolean` | No | `false` | Include serialized OpenMM `System` XML string in the response. |
| `output_dir` | `string \| null` | No | `null` | Optional directory to write `openmm_system.xml`, `.prmtop`/`.inpcrd`, and `.gro`/`.top`. |
| `timeout` | `integer` | No | `120` | Execution timeout budget in seconds (`[5, 600]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"parameterize"`. |
| `backend` | `string` | Always `"openff"`. |
| `openff_toolkit_version` | `string` | Installed `openff-toolkit` version. |
| `openff_interchange_version` | `string` | Installed `openff-interchange` version. |
| `force_field` | `string` | SMIRNOFF force field applied. |
| `charge_method` | `string` | Partial charge method applied (`"am1bcc"` or `"gasteiger"`). |
| `smiles` | `string` | Canonical SMILES (heavy-atom graph) perceived by OpenFF. |
| `n_atoms` | `integer` | Total atom count (including explicit hydrogens). |
| `n_bonds` | `integer` | Bond and constrained-bond parameter count. |
| `n_angles` | `integer` | Valence angle parameter count. |
| `n_torsions` | `integer` | Proper torsion parameter count. |
| `n_impropers` | `integer` | Improper torsion parameter count. |
| `total_charge` | `number` | Sum of assigned partial atomic charges. |
| `min_partial_charge` | `number` | Minimum atomic partial charge. |
| `max_partial_charge` | `number` | Maximum atomic partial charge. |
| `partial_charges` | `array` | Per-atom partial charges in elementary charge units ($e$). |
| `openmm_system_validated` | `boolean` | Whether OpenMM `Context` potential energy evaluation succeeded. |
| `openmm_num_forces` | `integer` | Number of OpenMM `Force` terms created in the `System`. |
| `openmm_force_names` | `array` | Names of OpenMM `Force` objects in the compiled `System`. |
| `openmm_potential_energy_kcal_mol` | `number` | Single-point OpenMM potential energy in $\mathrm{kcal\,mol^{-1}}$. |
| `openmm_system_xml` | `string \| null` | Serialized OpenMM `System` XML when `export_openmm_xml=true`, else `null`. |
| `output_dir` | `string \| null` | Directory containing exported parameter files, if requested. |
| `output_files` | `object` | Mapping of exported artifact paths (`openmm_xml`, `prmtop`, `inpcrd`, `gro`, `top`). |

## Limitations & Troubleshooting

- **Hardware**: Runs on CPU; AM1-BCC charge assignment via AmberTools `sqm` scales with ligand heavy-atom count (typically 1–5 seconds for drug-like molecules), whereas `gasteiger` completes in milliseconds.
- **3D coordinates & explicit hydrogens**: Inline `sdf` / `input_path` inputs require 3D coordinates; missing hydrogens are added automatically with coordinates via RDKit.
- **GROMACS box requirement**: When exporting GROMACS `.gro`/`.top` files for isolated non-periodic ligands via `output_dir`, a 4.0 nm cubic placeholder box is attached on the exported Interchange object to satisfy GROMACS 2020+ periodicity rules.

## Sources & Citation

**Source**:
- https://github.com/openforcefield/openff-toolkit
- https://github.com/openforcefield/openff-interchange
- https://doi.org/10.1021/acs.jctc.3c00039

**License**: MIT

**Citation**:
```bibtex
@article{boothroyd2023sage,
  author = {Boothroyd, Simon and Behara, Pavan Kumar and Madin, Owen C. and Hahn, David F. and Jang, Hyesu and Gapsys, Vytautas and Wagner, Jeffrey R. and Horton, Joshua T. and Dotson, David L. and Thompson, Matthew W. and Maat, Jessica and Gokey, Trevor and Wang, Lee-Ping and Cole, Daniel J. and Gilson, Michael K. and Chodera, John D. and Bayly, Christopher I. and Shirts, Michael R. and Mobley, David L.},
  title = {Development and Benchmarking of {Open Force Field} 2.0.0: The {Sage} Small Molecule Force Field},
  journal = {Journal of Chemical Theory and Computation},
  volume = {19},
  number = {11},
  pages = {3251--3275},
  year = {2023},
  doi = {10.1021/acs.jctc.3c00039}
}
```
