# xTB

![xTB Banner](assets/banner.jpg)

**xTB** is a semi-empirical extended tight-binding quantum chemistry program that computes molecular geometries, electronic properties, vibrational frequencies, and thermochemistry at orders of magnitude lower cost than Kohn-Sham density functional theory. It bridges classical force fields and ab initio quantum mechanics for medium-to-large bioorganic molecules, metal cofactors, and enzyme active-site cluster models.

The flagship **GFN2-xTB** Hamiltonian expands the total electronic energy up to second order in Mulliken charge fluctuations and incorporates anisotropic multipole electrostatics, shell-resolved exchange-correlation, and self-consistent D4 London dispersion interactions:

$$E_{\text{GFN2-xTB}} = E_{\text{rep}} + E_{\text{EHT}} + E_{\text{IES+IXC}} + E_{\text{AES}} + E_{\text{AXC}} + E_{\text{disp}}^{\text{D4}}$$

Along with GFN1-xTB and the polarizable GFN-FF force field, `xtb` supports analytical linearized Poisson-Boltzmann (`ALPB`) implicit solvation, geometry optimization (`ANCopt`), and numerical Hessian vibrational analysis.

In enzyme discovery and engineering, `xtb` is used to refine substrate and cofactor geometries, optimize active-site cluster models containing catalytic residues and coordinated metal ions, evaluate protonation-state energetics and HOMO-LUMO gaps, and verify stationary points via vibrational frequency checks.

**In ZymeKit:** This wrapper runs the local `xtb` binary on inline XYZ coordinates or an `.xyz` file (such as [`examples/glycine.xyz`](examples/glycine.xyz)) for GFN2-xTB, GFN1-xTB, or GFN-FF geometry optimization (`opt`), single-point evaluation (`sp`), input Hessian (`hess`), or combined optimization and Hessian (`ohess`) with optional ALPB implicit solvation, returning energies, HOMO-LUMO gap, dipole moment, gradient norm, partial charges, frequencies, and optimized XYZ coordinates.

## Installation & Model Weights

This toolkit requires no neural-network weights; it wraps the compiled `xtb` binary installed via `conda-forge` on `PATH` or alongside the active Python interpreter.

```bash
# Check an existing xtb environment
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check
```

To install `xtb` into a dedicated Conda environment:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

**Environment variables**:

- `XTB_BINARY`: optional explicit path to the `xtb` executable, overriding `PATH` lookup.
- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.
- `PYTHON_BIN`: Python interpreter used by `install.sh --check`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify xtb
python zymekit.py run xtb --example
python zymekit.py run xtb --file tools/molecular_modeling/quantum_chemistry/xtb/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["total_energy_eh"], result["homo_lumo_gap_ev"])
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/quantum_chemistry/xtb
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `xyz` | `string \| null` | No | `null` | Inline XYZ coordinate block (mutually exclusive with `input_path`). |
| `input_path` | `string \| null` | No | `null` | Path to an input `.xyz` file relative to cwd or toolkit directory. |
| `operation` | `string` | No | `"opt"` | Calculation mode: `"opt"`, `"sp"`, `"hess"`, or `"ohess"`. |
| `method` | `string` | No | `"gfn2"` | Method: `"gfn2"` (GFN2-xTB), `"gfn1"` (GFN1-xTB), or `"gfnff"` (GFN-FF). |
| `charge` | `integer` | No | `0` | Net integer molecular charge (`[-10, 10]`). |
| `uhf` | `integer` | No | `0` | Number of unpaired electrons (`[0, 10]`). |
| `solvent` | `string \| null` | No | `null` | Optional ALPB implicit solvent name (e.g., `"water"`), or `null` for gas phase. |
| `opt_level` | `string` | No | `"normal"` | Geometry convergence level (`"crude"` to `"verytight"`). |
| `threads` | `integer` | No | `2` | OpenMP thread count (`[1, 32]`). |
| `timeout` | `integer` | No | `120` | Subprocess timeout in seconds (`[5, 600]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Executed mode (`"opt"`, `"sp"`, `"hess"`, or `"ohess"`). |
| `method` | `string` | Executed Hamiltonian or force field (`"gfn2"`, `"gfn1"`, or `"gfnff"`). |
| `backend` | `string` | Always `"xtb"`. |
| `xtb_version` | `string` | Installed `xtb` version reported in stdout. |
| `atom_count` | `integer` | Number of atoms in the input structure. |
| `charge` | `integer` | Molecular charge used. |
| `uhf` | `integer` | Unpaired electron count used. |
| `solvent` | `string \| null` | ALPB solvent used, or `null` for gas phase. |
| `total_energy_eh` | `number` | Total energy in Hartrees ($\mathrm{E_h}$). |
| `gradient_norm` | `number \| null` | Final nuclear gradient norm in $\mathrm{E_h/\alpha}$. |
| `homo_lumo_gap_ev` | `number \| null` | Electronic HOMO–LUMO gap in eV (`null` for `gfnff`). |
| `dipole_debye` | `number \| null` | Molecular dipole moment magnitude in Debye (`null` for `gfnff`). |
| `total_free_energy_eh` | `number \| null` | Total Gibbs free energy in Hartrees for `"hess"` / `"ohess"`. |
| `lowest_frequency_cm1` | `number \| null` | Lowest non-zero vibrational frequency in $\mathrm{cm^{-1}}$ for Hessian runs. |
| `imaginary_frequencies` | `integer \| null` | Count of imaginary (negative) vibrational modes for Hessian runs. |
| `partial_charges` | `array \| null` | Atomic partial charges from `xtbout.json` (`null` for `gfnff`). |
| `optimized_xyz` | `string \| null` | Optimized XYZ coordinates for `"opt"` and `"ohess"`, or `null`. |

## Limitations & Troubleshooting

- **Hardware & size**: Runs on CPU with OpenMP threading (`threads`); validated for molecules up to 500 atoms. Larger active-site cluster models take longer during Hessian (`hess`/`ohess`) numerical differentiation.
- **GFN-FF electronic outputs**: `gfnff` is a classical polarizable force field and does not compute molecular orbitals; `homo_lumo_gap_ev`, `dipole_debye`, and `partial_charges` are `null`.
- **Charge/multiplicity consistency**: Ensure `charge` and `uhf` are consistent with the total electron parity of the input XYZ coordinates; odd-electron discrepancies cause SCF failure.

## Sources & Citation

**Source**:
- https://github.com/grimme-lab/xtb
- https://doi.org/10.1002/wcms.1493
- https://doi.org/10.1021/acs.jctc.8b01176

**License**: LGPL-3.0-or-later

**Citation**:
```bibtex
@article{bannwarth2021extended,
  author = {Bannwarth, Christoph and Caldeweyher, Eike and Ehlert, Sebastian and Hansen, Andreas and Pracht, Philipp and Seibert, Jakob and Spicher, Sebastian and Grimme, Stefan},
  title = {Extended tight-binding quantum chemistry methods},
  journal = {WIREs Computational Molecular Science},
  volume = {11},
  number = {2},
  pages = {e1493},
  year = {2021},
  doi = {10.1002/wcms.1493}
}

@article{bannwarth2019gfn2,
  author = {Bannwarth, Christoph and Ehlert, Sebastian and Grimme, Stefan},
  title = {{GFN2-xTB}---An Accurate and Broadly Parametrized Self-Consistent Tight-Binding Quantum Chemical Method with Multipole Electrostatics and Density-Dependent Dispersion Contributions},
  journal = {Journal of Chemical Theory and Computation},
  volume = {15},
  number = {3},
  pages = {1652--1671},
  year = {2019},
  doi = {10.1021/acs.jctc.8b01176}
}
```
