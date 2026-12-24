# ProDy

Count atoms, chains and residues from one PDB model using ProDy chain and atom filters.

## What It Does

ProDy is a widely used Python toolkit for protein structural dynamics analysis, featuring Gaussian and Anisotropic Network Models (GNM/ANM), normal mode analysis, and flexible atom-selection algebra over PDB structures. It is commonly used to characterize collective hinge motions, domain flexibility, and structural ensembles across homologous enzymes.

In ZymeKit, the standalone API currently exposes a lightweight PDB selection inspection operation: it parses a single PDB model with ProDy chain and atom filters and reports the resulting atom, chain, and residue counts.

**Scientific use cases:**
- Checking the exact size of a chain, backbone, or atom-filtered selection against a reference PDB structure prior to dynamics or normal-mode analysis.

## How It Works

The local adapter streams the supplied PDB file into ProDy while applying the requested model, chain, and atom-selection filters, then aggregates atom, chain, and residue counts strictly over the retained atoms.

### Elastic network normal mode analysis

For reference, ProDy's Gaussian and Anisotropic Network Models (GNM/ANM) represent the protein as a harmonic network of $C_\alpha$ atoms with Hessian $H$. Eigen-decomposition $H = \sum_k \lambda_k \mathbf{u}_k \mathbf{u}_k^\top$ yields the covariance matrix and mean-square fluctuations:

$$C = k_B T \sum_{k=7}^{3N} \frac{1}{\lambda_k}\,\mathbf{u}_k \mathbf{u}_k^\top, \qquad \langle \Delta \mathbf{r}_i^2 \rangle = \mathrm{tr}(C_{ii})$$

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-prody"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

Conda is the default. If its offline cache lacks ProDy, use `--offline-wheels` with a trusted local directory containing a compatible ProDy 2.6.1 wheel and all dependency wheels. Conda still needs cached Python 3.12 and pip packages. This mode requires an unused prefix, ignores `PYTHON_BIN`, and resolves the wheel directory from the calling directory.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-prody-offline"
./install.sh --offline-wheels ./wheels
./install.sh --check
```

The offline installer disables package indexes and source builds, runs `pip check`, verifies the imported ProDy version against [requirements.txt](requirements.txt) and runs the PDB regression test. If a dependency is missing, supply the matching wheel and retry with a new prefix. Existing environments are left untouched.

The CPU example was checked with ProDy 2.6.1 on Python 3.11.17 and 3.12.16.

prody==2.6.1. No separate data directory is required.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/conformational_dynamics/prody/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("prody", **req)
```

```bash
python zymekit.py run prody --input tools/molecular_modeling/conformational_dynamics/prody/examples/request.json
```

```bash
cd tools/molecular_modeling/conformational_dynamics/prody
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The bundled [1UBI PDB file](examples/1ubi.pdb) contains ubiquitin from [RCSB PDB](https://www.rcsb.org/structure/1UBI), with Cartesian coordinates in ångströms.

Chain A contains 76 alpha carbons and 304 backbone atoms. The complete structure includes solvent.

```python
from api import run
from example import request

result = run(**request)
assert result == {"atoms": 683, "chains": 1, "residues": 157}
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline PDB text. |
| `model` | `integer` | no | `1` | One-based model index for parsePDBStream. |
| `chain` | `string / null` | no | `None` | Distinct single-character chain IDs concatenated without separators. Omit for all. |
| `subset` | `string / null` | no | `None` | Select alpha carbons or backbone atoms with ProDy. Omit for all atoms. |

| Output Field | Type | Description |
|---|---|---|
| `atoms` | `integer` | Selected atoms. |
| `chains` | `integer` | ProDy chains in the selected rows. |
| `residues` | `integer` | ProDy residues in the selected rows. |

## Limitations & Troubleshooting

Only one PDB model is counted per request. Chain IDs must be single alphanumeric characters.

If a selection is empty, omit `chain` and `subset` and verify the chain IDs in column 22. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://prody.csb.pitt.edu/
```

### License

```yaml
data: 1UBI under the wwPDB CC0 data policy.
installed_distributions:
  prody:
    license: MIT License
    version: 2.6.1
redistribution: Review original terms before distributing.
reference: https://prody.csb.pitt.edu/
software: MIT
weights: Not used
```

### Citation

```bibtex
@misc{prody,
  title = {ProDy},
  howpublished = {\url{https://prody.csb.pitt.edu/}}
}
```
