# DRFP

![DRFP Banner](assets/banner.jpg)

**DRFP** (Differential Reaction Fingerprint) is an alignment-free binary molecular fingerprint representation designed specifically for chemical and biochemical reactions.

DRFP extracts circular molecular substructures (shingles) around atoms up to a configurable bond radius for reactants and products, computes the symmetric difference between the reactant and product shingle sets to isolate changed chemical environments, and hashes the resulting set into a fixed-length binary vector.

In enzyme discovery and engineering, DRFP provides fast reaction descriptors for reaction similarity searching, clustering enzymatic transformations, and featurizing biochemical reactions for machine learning models such as EnzymeCAGE.

**In ZymeKit:** This wrapper runs the local `DrfpEncoder` SDK on one reaction SMILES (`A>>B`, without name or agent fields) with configurable `bits`, `radius`, `min_radius`, `rings`, `root_central_atom`, and `include_hydrogens` options and returns the binary `fingerprint` vector.

## Installation & Model Weights

Use `./install.sh --check` to verify the active interpreter or set `PYTHON_BIN`. To install in a separate Conda environment on Linux x86-64, configure `HTTPS_PROXY` for downloads and run the following commands.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-drfp"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check-pins
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

[requirements.txt](requirements.txt) pins DRFP 0.3.6, its declared RDKit PyPI dependency and NumPy 1.26.4 for Python 3.11. No data directory or trained weights are required. A clean CPU installation passed with RDKit 2022.09.5. The loaded binary matched the pinned wheel. Seven fingerprint comparisons passed against the SDK in both the pinned environment and a separate compatibility check with RDKit 2026.03.6.

`--check` prints the loaded versions and checks compatibility. `--check-pins` and new installations require the pinned versions, a successful `pip check` and the tests. Both check modes leave the interpreter unchanged. Avoid mixing `rdkit` and `rdkit-pypi` in one environment. They can share import paths even when both distribution records exist.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run drfp --example
python zymekit.py run drfp --file tools/functional_annotation/reaction_informatics/drfp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/drfp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `reaction` | `string` | Yes | `—` | One reaction SMILES string in A>>B format without a name or agent field. |
| `bits` | `integer` | No | `2048` | n_folded_length fingerprint width |
| `radius` | `integer` | No | `3` | Largest neighborhood radius in bonds. |
| `min_radius` | `integer` | No | `0` | Use 0 to include single atoms or 1 to exclude them. |
| `rings` | `boolean` | No | `True` | Add complete rings as separate features. |
| `root_central_atom` | `boolean` | No | `True` | Root neighborhood SMILES at the central atom. |
| `include_hydrogens` | `boolean` | No | `False` | Expand hydrogen atoms when building neighborhoods. |

| Output Field | Type | Description |
|---|---|---|
| `fingerprint` | `array` | Ordered feature vector |

## Limitations & Troubleshooting

**Hardware:** CPU only. More hydrogen atoms and larger radii increase the number of graph operations.

Use one reaction without a name, a separate agent field or whitespace. Each dot-separated component must parse as an individual SMILES. Fingerprints describe changes in fragment sets. They do not establish chemical balance, reaction direction or feasibility.

**Troubleshooting:**

`call("C>>O", min_radius=2)` reports an invalid minimum radius. Use 0 or 1. If the legacy RDKit wheel fails to load, use the pinned NumPy 1.x release in an isolated environment.

## Sources & Citation

**Source**:
- https://github.com/reymond-group/drfp
- https://doi.org/10.1039/D1DD00006C

**Citation**:
```bibtex
@article{probst2022drfp,
  title = {Reaction Classification and Yield Prediction using the Differential Reaction Fingerprint {DRFP}},
  author = {Probst, Daniel and Schwaller, Philippe and Reymond, Jean-Louis},
  journal = {Digital Discovery},
  year = {2022},
  doi = {10.1039/D1DD00006C}
}
```
