# MACE-OFF23

![MACE-OFF23 Banner](assets/banner.jpg)

**MACE-OFF23** is a transferable equivariant machine-learning interatomic potential (MLIP) trained to ωB97M-D3(BJ)/def2-TZVPPD DFT accuracy for neutral organic and biomolecular systems.

Built on the Higher-Order Equivariant Message Passing (MACE) architecture, MACE-OFF23 predicts potential energies and analytical atomic forces across ten organic elements (H, C, N, O, F, P, S, Cl, Br, I) at orders-of-magnitude lower cost than hybrid DFT. Paired with the Atomic Simulation Environment (ASE), it supports single-point energy/force evaluation and BFGS/LBFGS geometry optimization on GPU or CPU.

In enzyme modeling and biocatalysis, MACE-OFF23 enables DFT-quality conformational relaxation of substrates, inhibitors, covalent intermediates, and truncated enzyme active-site clusters without requiring expensive quantum-chemistry calculations.

**In ZymeKit:** Runs local GPU/CPU single-point energy/force calculations (`sp`) and ASE geometry optimizations (`opt`) using cached `MACE-OFF23` model weights (`small`, `medium`, or `large`) via `mace-torch`.

## Installation & Model Weights

Create the Conda environment, download `MACE-OFF23_small.model` and `MACE-OFF23_medium.model`, and verify:

```bash
TOOL_PREFIX=/path/to/mace_off MACE_OFF_DATA=/path/to/MACE-OFF23 ./install.sh
TOOL_PREFIX=/path/to/mace_off MACE_OFF_DATA=/path/to/MACE-OFF23 ./install.sh --check
```

Environment variables:
- `MACE_OFF_DATA`: directory containing `MACE-OFF23_small.model`, `MACE-OFF23_medium.model`, and/or `MACE-OFF23_large.model`.
- `CUDA_VISIBLE_DEVICES`: select GPU index for accelerated inference.

## Quickstart

Run via the unified CLI:

```bash
python zymekit.py verify mace_off
python zymekit.py run mace_off --example
python zymekit.py run mace_off --file tools/molecular_modeling/quantum_chemistry/mace_off/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["total_energy_ev"], result["max_force_ev_a"], result["converged"])
```

```bash
cd tools/molecular_modeling/quantum_chemistry/mace_off
MACE_OFF_DATA=/path/to/MACE-OFF23 python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `xyz` | string \| null | No* | `null` | Inline XYZ coordinate block (mutually exclusive with `input_path`). |
| `input_path` | string \| null | No* | `null` | Path to an input `.xyz` file. |
| `operation` | string | No | `"opt"` | `"opt"` (geometry optimization) or `"sp"` (single-point energy & forces). |
| `model` | string | No | `"small"` | Pretrained MACE-OFF23 model tier: `"small"`, `"medium"`, or `"large"`. |
| `device` | string | No | `"auto"` | `"auto"`, `"cuda"`, or `"cpu"`. |
| `default_dtype` | string | No | `"float64"` | `"float64"` (recommended for optimization) or `"float32"`. |
| `fmax` | number | No | `0.02` | Force convergence threshold (eV/Å) for `"opt"`. |
| `max_steps` | integer | No | `150` | Maximum optimization steps (1–500). |
| `optimizer` | string | No | `"BFGS"` | ASE optimizer: `"BFGS"` or `"LBFGS"`. |
| `return_forces` | boolean | No | `true` | Include per-atom Cartesian force vectors `[fx, fy, fz]` in eV/Å. |

| Output Field | Type | Description |
|---|---|---|
| `backend` | string | Always `"mace_off"`. |
| `mace_version` | string | Installed `mace-torch` version. |
| `model` | string | Model size evaluated (`"small"`, `"medium"`, `"large"`). |
| `operation` | string | Executed calculation mode (`"opt"` or `"sp"`). |
| `device` | string | Device used (`"cuda"` or `"cpu"`). |
| `default_dtype` | string | Floating-point precision used. |
| `atom_count` | integer | Number of atoms in the structure. |
| `elements` | string[] | Sorted unique element symbols present. |
| `initial_energy_ev` | number | Initial potential energy in eV. |
| `total_energy_ev` | number | Final potential energy in eV. |
| `total_energy_kcal_mol` | number | Final potential energy in kcal/mol. |
| `energy_change_kcal_mol` | number | Optimization energy change in kcal/mol (`0.0` for `"sp"`). |
| `max_force_ev_a` | number | Maximum per-atom force norm in eV/Å. |
| `rms_force_ev_a` | number | RMS per-atom force norm in eV/Å. |
| `steps` | integer | Number of optimization steps taken. |
| `converged` | boolean | Whether optimization met `fmax` (always `true` for `"sp"`). |
| `forces_ev_a` | number[][3] \| null | Cartesian atomic forces in eV/Å when `return_forces=true`. |
| `optimized_xyz` | string \| null | Optimized XYZ coordinate block for `"opt"`. |

## Limitations & Troubleshooting

- **Supported elements**: MACE-OFF23 covers neutral organic molecules containing H, C, N, O, F, P, S, Cl, Br, and I. Transition metals and non-neutral formal charge states outside its training domain are not supported.
- **GPU recommended**: `float64` geometry optimization on large active-site clusters benefits substantially from a CUDA GPU (`CUDA_VISIBLE_DEVICES`).

## Sources & Citation

**Source**:
- https://github.com/ACEsuit/mace-off
- https://github.com/ACEsuit/mace

**License**: MIT

**Citation**:
```bibtex
@article{kovacs2025maceoff,
  title = {MACE-OFF: Short-Range Transferable Machine Learning Force Fields for Organic Molecules},
  author = {Kov{\'a}cs, D{\'a}vid P{\'e}ter and Moore, J. Harry and Browning, Nicholas J. and Batatia, Ilyes and Horton, Joshua T. and Pu, Yixuan and Kapil, Venkat and Witt, William C. and Magd{\u{a}}u, Ioan-Bogdan and Cole, Daniel J. and Cs{\'a}nyi, G{\'a}bor},
  journal = {Journal of the American Chemical Society},
  volume = {147},
  number = {21},
  pages = {17598--17611},
  year = {2025},
  doi = {10.1021/jacs.4c07099}
}
```
