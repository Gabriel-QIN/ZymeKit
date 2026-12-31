# ProDy

![ProDy Banner](assets/banner.jpg)

**ProDy** is an open-source Python package for protein structural dynamics analysis, normal mode modeling, and ensemble comparison. It addresses the challenge of inferring collective conformational motions, residue fluctuations, and evolutionary dynamics directly from 3D protein structures and sequence alignments.

ProDy provides a fast PDB parser and atom-selection algebra alongside elastic network models—including the Gaussian Network Model (GNM) and Anisotropic Network Model (ANM)—that represent a protein as a harmonic network of $C_\alpha$ atoms with Hessian $H$. Eigen-decomposition $H = \sum_k \lambda_k \mathbf{u}_k \mathbf{u}_k^\top$ yields the residue covariance matrix and mean-square fluctuations:

$$C = k_B T \sum_{k=7}^{3N} \frac{1}{\lambda_k}\,\mathbf{u}_k \mathbf{u}_k^\top, \qquad \langle \Delta \mathbf{r}_i^2 \rangle = \mathrm{tr}(C_{ii})$$

In enzyme discovery and engineering, ProDy is used to identify hinge regions, flexible active-site loops, and allosteric communication pathways, as well as to align and compare structural ensembles across homologous enzyme families.

**In ZymeKit:** This wrapper performs lightweight PDB parsing and selection inspection only: it parses one model from inline PDB text with `prody.parsePDBStream` using optional chain and atom-subset (`ca`, `bb`) filters and returns the resulting atom, chain, and residue counts without running elastic network or normal mode calculations.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run prody --example
python zymekit.py run prody --file tools/molecular_modeling/conformational_dynamics/prody/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/conformational_dynamics/prody
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://prody.csb.pitt.edu/
- https://github.com/prody/ProDy
- https://doi.org/10.1093/bioinformatics/btab187

**License**: MIT

**Citation**:
```bibtex
@article{zhang2021prody,
  author = {Zhang, She and Krieger, James M. and Zhang, Yan and Kaya, Cihan and Kaynak, Burak and Mikulska-Ruminska, Karolina and Doruker, Pemra and Li, Hongchun and Bahar, Ivet},
  title = {{ProDy} 2.0: increased scale and scope after 10 years of protein dynamics modelling with {Python}},
  journal = {Bioinformatics},
  year = {2021},
  volume = {37},
  number = {20},
  pages = {3657--3659},
  doi = {10.1093/bioinformatics/btab187}
}
```
