# DRFP

Compute a binary DRFP reaction fingerprint with selectable width, radius, ring, rooting and hydrogen options. Original repository: <https://github.com/reymond-group/drfp>.

## What It Does

DRFP (Differential Reaction Fingerprint) is a fast, atom-mapping-free reaction representation that captures the chemical transformation between reactants and products using circular molecular substructures. Because it encodes the symmetric difference of fragment sets across both sides of a reaction, it is widely used for reaction similarity search, enzyme-reaction modeling, and biocatalysis classification.

This toolkit computes a binary differential reaction fingerprint for a supplied reaction SMILES using DRFP 0.3.6, allowing control over fingerprint bit length, circular radius, ring inclusion, and explicit hydrogens.

**Scientific use cases:**

Generate fixed-length reaction vectors for similarity screening, clustering, or machine-learning features across biochemical reactions, or compare how encoder settings affect the resulting bit pattern. An unchanged reaction legitimately yields an all-zero vector.

- **Inputs:** `reaction`, `bits`, `radius`, `min_radius`, `rings`, `root_central_atom`, `include_hydrogens`.

- **Outputs:** `fingerprint`.

## How It Works

DRFP 0.3.6 extracts circular molecular substructures (and optionally rings) from the reactant side and product side separately, takes their symmetric difference to isolate features that change during the reaction, and hashes those features into a fixed-width binary bit vector. Increasing `bits` reduces the chance of hash collisions merging distinct substructures.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("drfp", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run drfp --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/drfp
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/reymond-group/drfp
- https://doi.org/10.1039/D1DD00006C
```

### License

```yaml
data: unverified
installed_distributions:
  drfp:
    license: MIT
    version: 0.3.6
  numpy:
    license: See distribution license
    version: 1.26.4
  rdkit-pypi:
    license: BSD-3-Clause
    version: 2022.9.5
  rdkit:
    license: BSD-3-Clause
    version: 2026.3.6
    note: The existing worker imports this distribution. The clean installation targets rdkit-pypi.
redistribution: Review original terms before distributing.
reference: https://github.com/reymond-group/drfp
software: See installed distribution metadata. Confirm the original license for release.
weights: Not used
```

### Citation

```bibtex
@article{probst2022drfp,
  title = {Reaction Classification and Yield Prediction using the Differential Reaction Fingerprint {DRFP}},
  author = {Probst, Daniel and Schwaller, Philippe and Reymond, Jean-Louis},
  journal = {Digital Discovery},
  year = {2022},
  doi = {10.1039/D1DD00006C}
}
```
