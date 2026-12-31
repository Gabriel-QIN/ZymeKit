# ProLIF

![ProLIF Banner](assets/banner.jpg)

**ProLIF** is a Python library for generating Protein–Ligand Interaction Fingerprints that encode non-covalent molecular contacts into structured, machine-readable representations. It addresses the need for reproducible, quantitative comparison of binding interactions across docked poses, experimental complexes, and molecular dynamics trajectories.

Built on RDKit and MDAnalysis, ProLIF perceives atom types and chemical patterns from 3D structures with explicit hydrogens and applies geometric distance and angular rules to detect hydrogen bonds, hydrophobic contacts, ionic interactions, and aromatic stacking. Encoded as binary fingerprint vectors $\mathbf{a}, \mathbf{b} \in \{0, 1\}^M$ across residues and interaction types, pose or frame similarity can be quantified via the Tanimoto coefficient:

$$T(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a}\cdot\mathbf{b}}{\|\mathbf{a}\|_2^2 + \|\mathbf{b}\|_2^2 - \mathbf{a}\cdot\mathbf{b}}$$

In enzyme discovery and engineering, ProLIF enables interaction-fingerprint clustering of docked substrate poses, tracking of catalytic-residue contact persistence along molecular dynamics trajectories, and feature generation for quantitative structure–activity and mutant-ranking models.

**In ZymeKit:** This wrapper parses two inline MOL2 or SDF molecular records sharing a single 3D coordinate frame via RDKit and runs `prolif.Fingerprint`, returning contact totals grouped by ProLIF interaction type (`counts`) and the number of interacting residue pairs (`pairs`).

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-prolif"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with ProLIF 2.2.1, RDKit 2022.09.1.

The [requirements file](requirements.txt) contains Conda Forge specifications for `conda create --file`. Use the supplied installer to resolve them.

The Conda environment pins MDAnalysis, NumPy and RDKit alongside ProLIF. Molecules must share a coordinate frame.

prolif==2.2.1, rdkit==2022.09.1. No separate data directory is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run prolif --example
python zymekit.py run prolif --file tools/molecular_modeling/molecular_interactions/prolif/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/molecular_interactions/prolif
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `first` | `string` | yes | `—` | One complete ASCII molecule record with finite 3D coordinates in angstroms. |
| `second` | `string` | yes | `—` | One complete ASCII molecule record with finite 3D coordinates in angstroms. |
| `file_format` | `string` | no | `'mol2'` | Apply the same RDKit file reader to both records. |
| `count` | `boolean` | no | `True` | ProLIF Fingerprint count flag. False keeps one event per type for each residue pair. |

| Output Field | Type | Description |
|---|---|---|
| `counts` | `object` | Contact counts by ProLIF interaction type. Empty when no contacts are reported. |
| `pairs` | `integer` | Number of residue pairs with at least one reported event. |

## Limitations & Troubleshooting

Each input must contain one 3D conformer with 1 to 256 atoms. Both files must use the same format and coordinate frame.

If an SDF record is incomplete, check for exactly one final `$$$$` line and select `file_format="sdf"`. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources & Citation

**Source**:
- https://github.com/chemosim-lab/ProLIF
- https://prolif.readthedocs.io/
- https://doi.org/10.1186/s13321-021-00548-6

**License**: Apache-2.0

**Citation**:
```bibtex
@article{bouysset2021prolif,
  author = {Bouysset, C{\'e}dric and Fiorucci, S{\'e}bastien},
  title = {{ProLIF}: a library to encode molecular interactions as fingerprints},
  journal = {Journal of Cheminformatics},
  year = {2021},
  volume = {13},
  number = {1},
  pages = {72},
  doi = {10.1186/s13321-021-00548-6}
}
```
