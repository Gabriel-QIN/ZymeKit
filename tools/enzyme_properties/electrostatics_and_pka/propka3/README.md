# PROPKA3

![PROPKA3 Banner](assets/banner.jpg)

**PROPKA3** is an empirical, structure-based electrostatic predictor that estimates residue-specific $\mathrm{p}K_a$ values, burial-induced $\mathrm{p}K_a$ shifts, and pH-dependent protonation states directly from three-dimensional protein coordinates.

Starting from reference solution $\mathrm{p}K_{\text{model}}$ values for each ionizable residue type (`ASP`, `GLU`, `HIS`, `CYS`, `TYR`, `LYS`, `ARG`, `N+`, `C-`), PROPKA3 evaluates desolvation penalties from local atomic burial, side-chain and backbone hydrogen-bonding networks, and Coulombic pair interactions across the folded 3D microenvironment:

$$\mathrm{p}K_a = \mathrm{p}K_{\text{model}} + \Delta\mathrm{p}K_{\text{desolvation}} + \Delta\mathrm{p}K_{\text{H-bond}} + \Delta\mathrm{p}K_{\text{charge}}$$

In enzyme discovery and mechanism analysis, PROPKA3 identifies catalytic general acids, bases, and nucleophiles whose $\mathrm{p}K_a$ values are strongly shifted away from solution values by buried active-site microenvironments (such as elevated carboxylate $\mathrm{p}K_a$ values in glycoside hydrolases and amylases), predicts net folded protein charge across reaction pH, and guides electrostatic engineering to tune optimal catalytic pH.

**In ZymeKit:** The standalone wrapper runs `propka.run.single` on an input `pdb_path` or inline `pdb_text` at a user-specified `ph`, with optional `chain` filtering and catalytic `query_residues` highlighting, returning per-residue `pka`, `model_pka`, `pka_shift`, `buried_pct`, `charge_at_ph`, `protonation_state`, and folded/unfolded net charges.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install dependencies**: `bash install.sh` or `pip install -r requirements.txt` (`propka>=3.5.0`).
- **Empirical parameter tables**: Bundled inside the `propka` Python package; no external weight download is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify propka3
python zymekit.py run propka3 --example
python zymekit.py run propka3 --file tools/enzyme_properties/electrostatics_and_pka/propka3/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/electrostatics_and_pka/propka3
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | Conditional | `null` | Path to an input PDB file (mutually exclusive with `pdb_text`). |
| `pdb_text` | `string \| null` | Conditional | `null` | Inline PDB coordinate text (mutually exclusive with `pdb_path`). |
| `ph` | `number` | No | `7.0` | Solution pH (`0.0`–`14.0`) used to compute residue protonation state and net charge. |
| `chain` | `string \| null` | No | `null` | Optional chain ID filter for reported residues (full structure is kept for electrostatics). |
| `query_residues` | `array \| null` | No | `null` | Optional residue selectors (e.g., `["A:179", "A:204"]`) extracted into `queried_residues`. |

| Output Field | Type | Description |
|---|---|---|
| `backend_version` | `string` | Installed PROPKA3 package version. |
| `ph` | `number` | Evaluated pH value. |
| `num_ionizable_residues` | `integer` | Count of reported titratable residues. |
| `folded_charge` | `number` | Net charge of the folded structure at the specified pH. |
| `unfolded_charge` | `number` | Reference net charge using unperturbed model $\mathrm{p}K_a$ values. |
| `protonated_count` | `integer` | Number of reported residues predominantly protonated at `ph`. |
| `deprotonated_count` | `integer` | Number of reported residues predominantly deprotonated at `ph`. |
| `residues` | `array` | List of residue objects (`resname`, `residue_type`, `chain`, `resseq`, `pka`, `model_pka`, `pka_shift`, `buried_pct`, `charge_at_ph`, `protonation_state`). |
| `queried_residues` | `array` | Matching subset of `residues` for `query_residues`. |

## Limitations & Troubleshooting

- Supports standard PDB coordinate input; mmCIF files should be converted to PDB beforehand.
- Empirical electrostatics do not replace explicit constant-pH MD or QM/MM calculations for tightly coupled metal-ligand clusters.
- Non-standard cofactors without PROPKA parameter entries may be ignored unless parameterized.

## Sources & Citation

**Source**:
- https://github.com/jensengroup/propka
- https://doi.org/10.1021/ct100578z

**License**: LGPL-2.1

**Citation**:
```bibtex
@article{Olsson2011,
  author = {Olsson, Mats H. M. and S{\o}ndergaard, Chresten R. and Rostkowski, Michal and Jensen, Jan H.},
  title = {PROPKA3: Consistent Treatment of Internal and Surface Residues in Empirical pKa Predictions},
  journal = {Journal of Chemical Theory and Computation},
  volume = {7},
  number = {2},
  pages = {525--537},
  year = {2011},
  doi = {10.1021/ct100578z}
}
```
