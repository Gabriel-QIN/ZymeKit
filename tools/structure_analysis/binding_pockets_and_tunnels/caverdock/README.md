# CaverDock

![CaverDock Banner](assets/banner.jpg)

**CaverDock** is an MPI-parallelized molecular docking engine for analyzing ligand binding and unbinding trajectories along protein tunnels and channels.

Built on an AutoDock Vina scoring engine with geometric disc constraints, CaverDock docks a flexible ligand iteratively across discretized slices (`.dsd` discs) of a CAVER tunnel to compute lower-bound (`lb`) and contiguous smoothed upper-bound (`ub`) binding-energy profiles. From the resulting profile, key transport energetics—including bound-state affinity ($E_{\mathrm{bound}}$), surface affinity ($E_{\mathrm{surface}}$), bottleneck peak energy ($E_{\max}$), and transport activation barrier ($E_a = E_{\max} - E_{\mathrm{bound}}$ for unbinding or $E_{\max} - E_{\mathrm{surface}}$ for binding)—are extracted directly.

In enzyme engineering, CaverDock is used to screen tunnel-lining mutations, identify steric or electrostatic transport bottlenecks, and prioritize substrate/product access pathways in buried active sites such as haloalkane dehalogenases, cytochrome P450s, and lipases.

**In ZymeKit:** Executes the local CaverDock C++/MPI binary via `mpirun` on supplied receptor PDBQT, ligand PDBQT, and discretized tunnel `.dsd` (or CAVER `.pdb` sphere) inputs, returning structured per-disc binding-energy profiles and optional multi-model trajectory PDBQT output.

## Installation & Model Weights

Install CaverDock 1.2 into a target prefix and run the self-test:

```bash
TOOL_PREFIX=/path/to/caverdock ./install.sh
TOOL_PREFIX=/path/to/caverdock ./install.sh --check
```

Environment variables:
- `CAVERDOCK_BINARY`: optional explicit path to the `caverdock` executable.
- `MPIRUN_BINARY`: optional explicit path to `mpirun`.
- Requires OpenMPI (`mpirun`) and Boost 1.74 runtime libraries (`libboost_serialization.so.1.74.0`, automatically loaded from `<prefix>/lib` if present).

## Quickstart

Run via the unified CLI:

```bash
python zymekit.py verify caverdock
python zymekit.py run caverdock --example
python zymekit.py run caverdock --file tools/structure_analysis/binding_pockets_and_tunnels/caverdock/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["activation_barrier_kcal_mol"], result["e_bound_kcal_mol"])
```

```bash
cd tools/structure_analysis/binding_pockets_and_tunnels/caverdock
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `receptor_pdbqt` | string \| null | No* | `null` | Inline receptor PDBQT text (mutually exclusive with `receptor_path`). |
| `receptor_path` | string \| null | No* | `null` | Path to receptor `.pdbqt` file. |
| `ligand_pdbqt` | string \| null | No* | `null` | Inline ligand PDBQT text (mutually exclusive with `ligand_path`). |
| `ligand_path` | string \| null | No* | `null` | Path to ligand `.pdbqt` file. |
| `tunnel_dsd` | string \| null | No* | `null` | Inline `.dsd` discretized tunnel or CAVER `.pdb` sphere tunnel. |
| `tunnel_path` | string \| null | No* | `null` | Path to `.dsd` or CAVER `.pdb` tunnel file. |
| `direction` | string | No | `"out"` | Transport direction: `"out"` (unbinding) or `"in"` (binding). |
| `mode` | string | No | `"lb"` | `"lb"` (lower-bound) or `"ub"` (smoothed contiguous upper-bound). |
| `center` | number[3] \| null | No | `null` | Docking box center `[x, y, z]` in Å (auto-computed if `null`). |
| `size` | number[3] \| null | No | `null` | Docking box dimensions `[sx, sy, sz]` in Å (auto-computed if `null`). |
| `exhaustiveness` | integer | No | `1` | Vina search exhaustiveness per disc (1–16). |
| `mpi_procs` | integer | No | `4` | Number of MPI processes (2–16). |
| `multiple_search` | integer | No | `3` | Number of forward/backtracking searches (1–10). |
| `seed` | integer | No | `42` | Random seed. |
| `include_trajectory_pdbqt` | boolean | No | `false` | Return full multi-model trajectory PDBQT string. |
| `timeout` | integer | No | `180` | Subprocess timeout in seconds (10–600). |

| Output Field | Type | Description |
|---|---|---|
| `backend` | string | Always `"caverdock"`. |
| `caverdock_version` | string | Reported CaverDock binary version. |
| `mode` | string | Executed trajectory mode (`"lb"` or `"ub"`). |
| `direction` | string | Executed transport direction (`"out"` or `"in"`). |
| `disc_count` | integer | Number of discs in the input tunnel. |
| `evaluated_discs` | integer | Number of discs parsed from the computed trajectory. |
| `tunnel_length_a` | number | Cumulative tunnel arc length in Å. |
| `bottleneck_radius_a` | number | Minimum disc radius along the tunnel in Å. |
| `e_bound_kcal_mol` | number | Binding energy at the active-site end (kcal/mol). |
| `e_surface_kcal_mol` | number | Binding energy at the tunnel mouth (kcal/mol). |
| `e_min_kcal_mol` | number | Minimum binding energy along the trajectory (kcal/mol). |
| `e_max_kcal_mol` | number | Peak binding energy (barrier top) along the trajectory (kcal/mol). |
| `activation_barrier_kcal_mol` | number | Transport activation barrier $E_a$ (kcal/mol). |
| `binding_energy_profile` | array | Per-disc `{disc_index, distance_a, radius_a, energy_kcal_mol}` records. |
| `trajectory_pdbqt` | string \| null | Multi-model PDBQT trajectory when `include_trajectory_pdbqt=true`. |

## Limitations & Troubleshooting

- **CPU / MPI only**: CaverDock requires at least 2 MPI processes (`mpirun -np >= 2`). On machines with fewer physical cores, `--oversubscribe` is automatically passed to OpenMPI.
- **Receptor rigidity**: Standard CaverDock keeps the receptor rigid; large induced-fit bottlenecks may require lower-bound (`lb`) analysis or flexible-sidechain docking.
- **Missing `libboost_serialization.so.1.74.0`**: Ensure the Boost 1.74 serialization shared library is installed on the host or placed in `<caverdock_prefix>/lib`.

## Sources & Citation

**Source**:
- https://loschmidt.chemi.muni.cz/caverdock/
- https://doi.org/10.1093/bioinformatics/btz386

**Citation**:
```bibtex
@article{vavra2019caverdock,
  title = {CaverDock: a molecular docking-based tool to analyse ligand transport through protein tunnels and channels},
  author = {Vavra, Ondrej and Filipovic, Jiri and Plhak, Jan and Bednar, David and Marques, Sergio M. and Brezovsky, Jan and Stourac, Jan and Matyska, Ludek and Damborsky, Jiri},
  journal = {Bioinformatics},
  volume = {35},
  number = {23},
  pages = {4986--4993},
  year = {2019},
  doi = {10.1093/bioinformatics/btz386}
}
```
