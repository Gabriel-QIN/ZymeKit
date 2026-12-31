# FoldX

![FoldX Banner](assets/banner.jpg)

**FoldX** is an empirical force-field suite that quantifies protein thermodynamic stability, mutation-induced folding free-energy changes ($\Delta\Delta G$), and protein–protein binding energetics directly from 3D structures.

FoldX evaluates macromolecular structures with an empirical energy function combining van der Waals interactions, hydrophobic and polar solvation, water bridges, hydrogen bonds, electrostatics, backbone and side-chain entropic costs, and steric clash penalties:

$$\Delta G = a_{\mathrm{vdw}}\Delta G_{\mathrm{vdw}} + a_{\mathrm{solvH}}\Delta G_{\mathrm{solvH}} + a_{\mathrm{solvP}}\Delta G_{\mathrm{solvP}} + a_{\mathrm{wb}}\Delta G_{\mathrm{wb}} + a_{\mathrm{hbond}}\Delta G_{\mathrm{hbond}} + a_{\mathrm{el}}\Delta G_{\mathrm{el}} + a_{\mathrm{kon}}\Delta G_{\mathrm{kon}} + a_{\mathrm{mc}}T\Delta S_{\mathrm{mc}} + a_{\mathrm{sc}}T\Delta S_{\mathrm{sc}} + a_{\mathrm{clash}}\Delta G_{\mathrm{clash}}$$

For single or multi-site substitutions, side-chain rotamer optimization compares mutant and wild-type structures averaged over repeated runs to estimate $\Delta\Delta G = \Delta G_{\mathrm{mut}} - \Delta G_{\mathrm{wt}}$, where negative values indicate stabilizing mutations and positive values indicate destabilizing mutations.

In enzyme discovery and engineering, FoldX is widely used to triage point and combinatorial variants for thermostability campaigns, relax local steric clashes in crystallographic or predicted enzyme models, and evaluate mutational effects across catalytic-domain or oligomeric interfaces before experimental screening.

**In ZymeKit:** The standalone wrapper dispatches four commands (`build_model`, `repair_pdb`, `stability`, and `analyse_complex`) against a user-installed, separately licensed local FoldX binary (`FOLDX_BIN`, `$FOLDX_DATA/foldx`, or `~/foldx/foldx`). Given an input `pdb_path` and operation parameters (`mutations`, `number_of_runs`, `analyse_complex_chains`, `output_dir`, and `timeout`), it returns parsed per-mutation $\Delta\Delta G$ values and energy terms, repaired PDB paths, absolute stability energies, or complex interface summaries.

## Installation & Model Weights
FoldX is **license-restricted** and cannot be redistributed in this repository. To install it manually:

1. Obtain an academic or commercial license at [https://foldxsuite.crg.eu/](https://foldxsuite.crg.eu/).
2. Download the Linux archive (`foldx5_Linux_0.zip`) and unpack it.
3. Make the binary executable (`chmod +x foldx_20261231`) and create a symlink or copy it to `~/foldx/foldx` (or place it under `data/protein_engineering/mutation_effects/foldx/foldx`, or set `FOLDX_BIN` / `FOLDX_DATA`).

### Binary Resolution Order
`api.py` and `install.sh` check the following locations in order:
1. `FOLDX_BIN` environment variable
2. `$FOLDX_DATA/foldx`
3. `~/foldx/foldx`
4. `data/protein_engineering/mutation_effects/foldx/foldx`

If no executable is found, `api.py` returns a structured error (`error_type: "missing_binary"`) pointing to [https://foldxsuite.crg.eu/](https://foldxsuite.crg.eu/) and `~/foldx/foldx`.

### Environment Check
```bash
./install.sh --check
python3 api.py --check
```

### Archive Notes
- `foldx5_Linux_0.zip` contains `foldx_20261231` (FoldX 5.1), `yasaraPlugin.zip`, and `molecules/*.json` nucleotide parameter files. Unpacked locally to `data/protein_engineering/mutation_effects/foldx/` with symlink `foldx -> foldx_20261231`.
- `foldxproLinux.zip` (also inspected during setup) contains `foldxpro_20261231/foldxpro20261231`, `rotabase.txt`, `yasaraPlugin.zip`, and the same `molecules/*.json` directory. It is not required for standard FoldX 5.1 operations.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run foldx --example
python zymekit.py run foldx --file tools/protein_engineering/mutation_effects/foldx/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/mutation_effects/foldx
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | Yes | — | One of `build_model`, `repair_pdb`, `stability`, `analyse_complex`. |
| `pdb_path` | `string` | Yes | — | Path to the input PDB file. |
| `mutations` | `array[string]` | For `build_model` | — | FoldX mutation specs, e.g. `["MA1A", "QA2E"]`. |
| `number_of_runs` | `integer` | No | `1` | Number of `BuildModel` runs to average over. |
| `analyse_complex_chains` | `string` | No | `null` | Comma-separated chain groups for `analyse_complex`, e.g. `"A,B"`. |
| `output_dir` | `string` | For `repair_pdb` | temp dir | Directory to persist generated FoldX files. |
| `timeout` | `integer` | No | `300` | Subprocess timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `status` | `string` | `"ok"` on success, `"error"` on failure. |
| `tool` | `string` | `"foldx"`. |
| `operation` | `string` | Executed operation name. |
| `foldx_bin` | `string` | Resolved path to the FoldX executable. |
| `results` | `array[object]` | (`build_model`) Per-mutation `mutation`, `ddg`, `sd`, and full `energy_terms`. |
| `repaired_pdb` | `string` | (`repair_pdb`) Path to `<stem>_Repair.pdb`. |
| `total_energy` | `number` | (`stability`) Total FoldX stability energy. |
| `summary` | `array[object]` | (`analyse_complex`) Parsed rows from `Summary_<stem>_AC.fxout`. |

## Limitations & Troubleshooting
- **Missing binary (`error_type: "missing_binary"`)**: Obtain a license at [https://foldxsuite.crg.eu/](https://foldxsuite.crg.eu/) and place the executable at `~/foldx/foldx` (or set `FOLDX_BIN` / `FOLDX_DATA`).
- **Redistribution**: Do not commit the FoldX binary, `rotabase.txt`, or parameter files to Git.
- **No external Python dependencies**: `api.py` uses only the Python standard library.

## Sources & Citation

**Source**:
- https://foldxsuite.crg.eu/
- https://doi.org/10.1093/bioinformatics/btz184

**License**: License-restricted (academic or commercial license required)

**Citation**:
```bibtex
@article{delgado2019foldx,
  title = {FoldX 5.0: working with {RNA}, small molecules and a new graphical interface},
  author = {Delgado, Javier and Radusky, Leandro G. and Cianferoni, Damiano and Serrano, Luis},
  journal = {Bioinformatics},
  volume = {35},
  number = {20},
  pages = {4168--4169},
  year = {2019},
  doi = {10.1093/bioinformatics/btz184}
}
```
