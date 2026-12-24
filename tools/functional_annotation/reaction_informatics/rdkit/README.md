# RDKit

Calculate molecular formula and average mass with RDKit from one inline SMILES or SDF record. Exact mass and isotope-aware formulas are optional. Original repository: <https://www.rdkit.org/>.

## What It Does

RDKit is the standard open-source cheminformatics toolkit for parsing, sanitizing, and computing physicochemical descriptors of small-molecule structures. Accurate formula and molecular-mass calculations are foundational for validating substrate/product stoichiometry, mass-spectrometry workflows, and biochemical reaction databases.

This toolkit parses a single inline SMILES string or SD record with RDKit and returns its molecular formula and average molecular mass, with options for exact monoisotopic mass and isotope-labeled formulas.

**Scientific use cases:**

Verify whether two chemical representations correspond to the same molecular formula and mass, compute exact masses for MS annotation, or inspect how isotopic labeling alters the reported formula and weight. Distinct constitutional isomers can share identical formula and mass values.

- **Inputs:** `smiles`, `sdf`, `separate_isotopes`, `include_exact_mass`.

- **Outputs:** `formula`, `mass_da`, `exact_mass_da`.

## How It Works

RDKit parses and sanitizes the molecular graph using `MolFromSmiles` or `ForwardSDMolSupplier`, then computes `CalcMolFormula` over explicit atoms and inferred hydrogens. Average molecular mass (`MolWt`) uses standard atomic weights for unspecified isotopes, whereas `CalcExactMolWt` sums exact monoisotopic masses.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("rdkit", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run rdkit --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/rdkit
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.rdkit.org/
- https://www.rdkit.org/docs/source/rdkit.Chem.rdmolfiles.html
- https://www.rdkit.org/docs/source/rdkit.Chem.rdMolDescriptors.html
```

### License

```yaml
data: unverified
installed_distributions:
  rdkit:
    license: BSD-3-Clause
    version: 2026.9.3
redistribution: Review original terms before distributing.
reference: https://www.rdkit.org/
software: See installed distribution metadata. Confirm the original license for release.
weights: Not used
```

### Citation

```bibtex
@misc{rdkit,
  title = {RDKit},
  howpublished = {\url{https://www.rdkit.org/}}
}
```
