# RDKit

![RDKit Banner](assets/banner.jpg)

**RDKit** is an open-source cheminformatics toolkit written in C++ and Python for parsing, validating, manipulating, and computing molecular descriptors from chemical structures.

RDKit converts standardized chemical representations such as SMILES strings and V2000/V3000 SDF records into molecular graph objects, enabling deterministic calculation of elemental composition, isotope-resolved molecular formulas, average molecular weight, and monoisotopic exact mass.

In enzyme discovery and engineering, RDKit supports substrate and product structure validation, formula and mass verification for reaction balancing and mass-spectrometry workflows, and general small-molecule preprocessing.

**In ZymeKit:** This wrapper parses one inline ASCII `smiles` string or one inline V2000/V3000 `sdf` record using local RDKit and returns its molecular `formula` and average mass (`mass_da`), with optional isotope separation (`separate_isotopes`) and monoisotopic `exact_mass_da`.

## Installation & Model Weights

Use `./install.sh --check` to verify an existing environment. To reuse its Python interpreter, set `PYTHON_BIN`. For a dedicated prefix, set `HTTPS_PROXY` before downloading and run the following in the copied toolkit directory.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-rdkit"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

The [pinned wheel](requirements.txt) is RDKit 2026.9.3. The reference checks used Python 3.13 on Linux x86-64. There are no external weights or data files.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rdkit --example
python zymekit.py run rdkit --file tools/functional_annotation/reaction_informatics/rdkit/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/rdkit
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `smiles` | `string | null` | No | `None` | One ASCII SMILES record without a title. Supply either smiles or sdf. |
| `sdf` | `string | null` | No | `None` | One inline V2000 or V3000 SD record terminated by $$$$. |
| `separate_isotopes` | `boolean` | No | `False` | Show specified isotopes separately in the molecular formula. |
| `include_exact_mass` | `boolean` | No | `False` | Also calculate exact_mass_da using CalcExactMolWt. |

| Output Field | Type | Description |
|---|---|---|
| `formula` | `string` | Molecular formula including any formal charge. |
| `mass_da` | `number` | Average molecular mass in daltons |
| `exact_mass_da` | `number` | Optional RDKit exact mass in daltons, honoring specified isotope labels. |

## Limitations & Troubleshooting

**Hardware:** CPU only. The SD record is read into memory.

For disconnected structures, descriptors include all components. Dummy and query atoms with unspecified elemental composition are rejected. Coordinates and SD property fields do not enter the descriptor calculation.

**Troubleshooting:**

`call(smiles="O", sdf="...")` returns an error. Remove one molecular input. For SD files, preserve the title and counts lines and the final record separator. The [tests](test_api.py) include both SD versions, CRLF, isotope labels, invalid inputs and multi-record rejection.

## Sources & Citation

**Source**:
- https://www.rdkit.org/
- https://github.com/rdkit/rdkit

**Citation**:
```bibtex
@misc{rdkit,
  title = {{RDKit}: Open-source cheminformatics},
  howpublished = {\url{https://www.rdkit.org/}}
}
```
