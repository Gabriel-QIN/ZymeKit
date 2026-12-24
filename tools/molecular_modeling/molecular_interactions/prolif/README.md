# ProLIF

Count ProLIF contacts between two supplied MOL2 or SDF molecules sharing one coordinate frame.

## What It Does

ProLIF (Protein–Ligand Interaction Fingerprints) encodes non-covalent contacts between molecules into structured residue-pair interaction fingerprints suitable for comparing docked poses, crystal complexes, and molecular dynamics frames. Built on RDKit and MDAnalysis, it supports reproducible geometric detection of hydrogen bonds, hydrophobic contacts, and electrostatic interactions across chemical formats.

In ZymeKit, this standalone API reads two supplied MOL2 or SDF molecules sharing a single coordinate frame and returns ProLIF contact counts grouped by residue pair and interaction type.

**Scientific use cases:**
- Quantifying and comparing non-covalent contact totals across different molecular encodings (such as MOL2 versus SDF) of the same coordinate pair.

## How It Works

RDKit parses the two supplied molecular records with explicit hydrogens preserved in their shared coordinate frame. ProLIF evaluates its geometric interaction rules across the pair and groups detected contact events by residue pair and interaction type.

### Interaction fingerprint similarity

For reference, ProLIF encodes detected protein-ligand interactions across residues as a binary fingerprint vector $\mathbf{b} \in \{0, 1\}^M$. Similarity between two poses or frames $\mathbf{a}, \mathbf{b}$ is quantified by the Tanimoto coefficient:

$$T(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a}\cdot\mathbf{b}}{\|\mathbf{a}\|_2^2 + \|\mathbf{b}\|_2^2 - \mathbf{a}\cdot\mathbf{b}}$$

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/molecular_interactions/prolif/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("prolif", **req)
```

```bash
python zymekit.py run prolif --input tools/molecular_modeling/molecular_interactions/prolif/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_interactions/prolif
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[Python example](example.py) · [Donor MOL2](examples/donor.mol2) · [Acceptor MOL2](examples/acceptor.mol2) · [JSON request](examples/request.json)

The [ProLIF 2.2.1](https://github.com/chemosim-lab/ProLIF) sample files `prolif/data/donor.mol2` and `prolif/data/acceptor.mol2` describe two water molecules with explicit hydrogens. We removed trailing whitespace and added a change notice to each record. The JSON request embeds these modified records. Each file contains one molecule with coordinates in ångströms in the same reference frame. Preserve the TRIPOS headers, atom types, bond records and coordinates. SMILES alone cannot specify the relative positions required for this calculation.

The [donor SDF](examples/donor.sdf) and [acceptor SDF](examples/acceptor.sdf) were written with RDKit from the two MOL2 files, preserving explicit hydrogens and coordinates. Both formats yield one pair. The default format is `mol2`.

```bash
python example.py --format mol2
python example.py --format sdf
```

```python
from api import run
from example import request

result = run(**request)
assert result["pairs"] == 1 and result["counts"] == {"VdWContact": 5, "HBDonor": 1}
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://prolif.readthedocs.io/
```

### License

```yaml
software: Apache-2.0
reference: https://pypi.org/project/prolif/2.2.1/
copyright: Copyright 2017-2026 Cédric BOUYSSET
license_file: LICENSE.ProLIF
data: >-
  ProLIF 2.2.1 includes prolif/data/donor.mol2 and prolif/data/acceptor.mol2.
  Its package metadata covers files in subdirectories under Apache-2.0 unless
  otherwise noted. Neither water sample has a separate license notice.
changes: >-
  enzyme-tools removed trailing whitespace, added change notices, embedded the
  MOL2 records in examples/request.json and converted both to SDF with RDKit.
redistribution: >-
  Supply LICENSE.ProLIF with these samples and derivatives. Preserve applicable
  attribution and copyright notices and mark changes in modified files.
  No separate NOTICE was listed in the installed 2.2.1 distribution.
weights: Not used
```

### Citation

```bibtex
@misc{prolif,
  title = {ProLIF},
  howpublished = {\url{https://prolif.readthedocs.io/}}
}
```
