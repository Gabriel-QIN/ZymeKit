# BioEmu2 trajectory file reader

Inspect an existing [PDBx/mmCIF topology](examples/topology.cif) and [binary XTC trajectory](examples/samples.xtc).

![overview asset](assets/emu.png)

## What It Does

BioEmu2 extends score-based generative equilibrium ensemble modeling with improved sampling efficiency and conditioning, enabling faster exploration of alternative protein conformational states. When working with generated ensembles, reliable validation of paired topology and binary trajectory files is essential before running downstream structural or free-energy analyses.

In ZymeKit, this standalone API provides the BioEmu2 trajectory file reader: it inspects an existing [PDBx/mmCIF topology](examples/topology.cif) and [binary XTC trajectory](examples/samples.xtc), counts atoms and complete frames, verifies finite coordinates, and summarizes Cartesian bounds in ångströms or nanometers. It runs independently of BioEmu2 model inference, MCP, and the surrounding repository.

**Scientific use cases:**
- Verifying trajectory file integrity after transfers and counting complete recorded frames.
- Comparing the first trajectory frame's coordinates against the paired mmCIF topology to spot mismatched files, altered atom ordering, or shifted coordinate origins.

## How It Works

The BioEmu2 [trajectory writer](https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/src/bioemu2/trajectory_io.py) stores the first frame in `topology.cif` (in ångströms) and the coordinate series in `samples.xtc` (in nanometers, with no atom names). The local reader converts between the two unit systems (1 nm = 10 Å) when checking consistency and computing bounds.

For context, BioEmu2's generative model targets equilibrium conformational distributions with improved sampling efficiency and conditioning:

$$p_\theta(\mathbf{x}_0 \mid \text{seq}) \propto \exp\bigl(-\beta E_{\text{eff}}(\mathbf{x}_0, \text{seq})\bigr)$$

## Installation & Model Weights

From a copy of this directory, test an existing Python environment with [install.sh](install.sh). The check runs [real file tests](test_api.py) offline.

```bash
./install.sh --check
```

For a dedicated Conda environment, configure `HTTPS_PROXY` before downloading packages and run the following commands in a shell with `PYTHON_BIN` unset.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-bioemu2-reader"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

An explicit `TOOL_PREFIX` takes precedence over `PYTHON_BIN`, including during `--check`. Both paths resolve from the calling directory. A check fails if the requested prefix is missing. With no explicit prefix, the installer first tries the active Python interpreter. Set `PYTHON_BIN` to check an existing interpreter directly. The installer reuses a selected environment without changing it. If a requested prefix is absent, it creates a Python 3.11 environment from conda-forge, runs `python -m pip check` and tests the reader. A clean Linux x86-64 installation passed dependency checks and real file tests with Python 3.11.18, MDTraj 1.11.1, Biotite 1.6.0 and NumPy 2.3.5.

The reader uses MDTraj for XTC decoding, Biotite for mmCIF atom records and NumPy for finite checks and coordinate reductions. The dedicated Conda environment uses the exact versions in [requirements.txt](requirements.txt). A reused environment passed with Python 3.11.17, MDTraj 1.10.3, Biotite 1.6.0 and NumPy 1.26.4. The reader needs no model weights, databases, GPU, service or network access.

The optional [source inventory](source.py) is independent of the reader. Run `python source.py check` to compare the Git blob IDs and SHA-256 digests of a local source copy with [source.lock.json](source.lock.json). Set `BIOEMU2_SOURCE_DIR` to an existing checkout or use the default `upstream/`. The separate `python source.py install` command stages only the files in the lock, using an existing checkout or the configured HTTPS proxy. Optional `BIOEMU2_WEIGHTS_DIR` and `BIOEMU2_DATABASE_DIR` settings report directory presence only. These checks do not establish runtime availability.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/conformational_dynamics/bioemu2/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("bioemu2", **req)
```

```bash
python zymekit.py run bioemu2 --input tools/molecular_modeling/conformational_dynamics/bioemu2/examples/request.json
```

```bash
cd tools/molecular_modeling/conformational_dynamics/bioemu2
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

Run [example.py](example.py) with `python example.py` or pass the [equivalent JSON request](examples/request.json) to `python api.py < examples/request.json`. The example selects frames 0 and 2.

```python
from api import read_files

result = read_files("examples/topology.cif", "examples/samples.xtc", stride=2)
assert (result["frames"], result["atoms"], result["selected_frames"]) == (4, 76, 2)
assert abs(result["max_xyz"][2] - 31.67) < 0.00001
```

The input contains the first four models from the [2K39 NMR ensemble](https://www.rcsb.org/structure/2K39) as distributed in ProDy 2.6.1's `pdb2k39_ca.pdb`. Each model retains the 76 Cα atoms in file order. Biotite wrote model 1 to mmCIF. MDTraj wrote models 1–4 to XTC with 0.001 nm precision. The XTC frames represent deposited conformers. Their order carries no elapsed-time interpretation. The example tests format conversion using deposited coordinates.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `topology_cif` | `string` | yes | `—` | ASCII PDBx/mmCIF text containing one model, in XTC atom order. Coordinates in angstroms. |
| `samples_xtc_base64` | `string` | yes | `—` | Standard Base64 for a binary XTC file up to 24 MiB, without whitespace. |
| `stride` | `integer` | no | `1` | Include frames 0, stride, 2*stride, ... in the coordinate bounds. All frames are checked. |
| `length_unit` | `string` | no | `'angstrom'` | Output length unit. The native XTC coordinate unit is nm. |

| Output Field | Type | Description |
|---|---|---|
| `atoms` | `integer` | Number of topology atoms and coordinates per XTC frame. |
| `frames` | `integer` | Number of complete XTC frames before selection. |
| `stride` | `integer` | Applied selection interval in frames. |
| `selected_frames` | `integer` | Number of frames contributing to the coordinate bounds. |
| `length_unit` | `string` | Applied length unit for all coordinate fields and the maximum difference. |
| `first_atom_xyz` | `array` | XTC coordinates of the first atom in frame 0, in length_unit. |
| `min_xyz` | `array` | Per-axis minima across all atoms in selected frames, in length_unit. |
| `max_xyz` | `array` | Per-axis maxima across all atoms in selected frames, in length_unit. |
| `first_frame_max_abs_delta` | `number` | Largest absolute per-coordinate difference between the mmCIF model and XTC frame 0 in stored atom order, in length_unit. |

## Limitations & Troubleshooting

The file operation checks structure and numeric integrity. Equal counts cannot prove that two files use the same atom order. XTC compression can introduce small first-frame differences. The reader performs no alignment, physical validity assessment, simulation, structure prediction or model loading.

The full BioEmu2 runtime remains **MISSING_DEPENDENCY**. Its original package manifest specifies Python 3.12 or newer and additional scientific dependencies. The reader and its tests require none of those model-specific components.

- **Atom count mismatch**. Supply the topology from the same export and check whether alternate-location rows were removed from one file.
- **Truncated XTC coordinates**. Check the complete binary against its source. Base64 must contain the entire file without line breaks.
- **Import failure**. Point `PYTHON_BIN` at an environment with the three reader packages and run `./install.sh --check`. A package listing alone cannot verify that its compiled modules load.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/src/bioemu2/trajectory_io.py
- https://www.rcsb.org/structure/2K39
- https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/NOTICES.md
- https://www.wwpdb.org/about/usage-policies
- https://github.com/microsoft/bioemu2/tree/c87387a640c2a63d4a187f24c55e93552429903e
- https://mdtraj.org/1.10.3/api/generated/mdtraj.formats.XTCTrajectoryFile.html
- https://www.biotite-python.org/latest/apidoc/biotite.structure.io.pdbx.get_structure.html
- https://doi.org/10.2210/pdb2K39/pdb
- https://pypi.org/project/ProDy/2.6.1/
- https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/LICENSE
- https://github.com/prody/ProDy
- https://github.com/microsoft/bioemu2
- https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/pyproject.toml
- https://doi.org/10.1016/j.bpj.2015.08.015
- https://doi.org/10.1186/s12859-018-2367-z
```

### License

```yaml
software: MIT for Microsoft-authored BioEmu2 source
reference: https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/LICENSE
redistribution: Retain the copyright and permission notices for the original software. Review original third-party notices separately.
notices: https://github.com/microsoft/bioemu2/blob/c87387a640c2a63d4a187f24c55e93552429903e/NOTICES.md
data: PDB 2K39 deposited coordinates, CC0 under the wwPDB usage policy.
data_reference: https://www.wwpdb.org/about/usage-policies
weights: No model weights are required or bundled with this reader.
dependencies:
  mdtraj: LGPL-2.1-or-later
  biotite: BSD-3-Clause
  numpy: BSD-3-Clause with additional notices for bundled libraries
fixture:
  source: ProDy 2.6.1 prody/tests/datafiles/pdb2k39_ca.pdb
  source_sha256: fbeaed961e6564d5ff077cf6d79b43d2edc6c8e9896aa1753a5a78f80f57af48
  conversion: First model to PDBx/mmCIF with Biotite 1.6.0 and first four models to XTC with MDTraj 1.10.3.
  topology_cif_sha256: d49aa02050a9d574b030dd0b6cebddd3f618a40fee1c7072d79228e5f2911842
  samples_xtc_sha256: 14ac94f33c772a717aba5506a35dc30c6eb10da3e135087db10ac6dfa1441dfb
  source_package: ProDy, MIT License, Copyright (C) 2010-2014 University of Pittsburgh.
  source_package_reference: https://github.com/prody/ProDy
```

### Citation

```bibtex
@misc{bioemu2,
  author = {{Microsoft Research}},
  title = {{BioEmu2}: trajectory file format and source},
  howpublished = {\url{https://github.com/microsoft/bioemu2/tree/c87387a640c2a63d4a187f24c55e93552429903e}},
  note = {Original package version 0.1.0rc0}
}

@misc{pdb2k39,
  title = {{PDB} entry {2K39}, ubiquitin ensemble},
  publisher = {Worldwide Protein Data Bank},
  doi = {10.2210/pdb2K39/pdb},
  note = {First four models, alpha carbon coordinates from the ProDy 2.6.1 test data}
}

@article{mcgibbon2015mdtraj,
  author = {McGibbon, Robert T. and others},
  title = {{MDTraj}: A Modern Open Library for the Analysis of Molecular Dynamics Trajectories},
  year = {2015},
  journal = {Biophysical Journal},
  doi = {10.1016/j.bpj.2015.08.015}
}

@article{kunzmann2018biotite,
  author = {Kunzmann, Patrick and Hamacher, Kay},
  title = {{Biotite}: a unifying open source computational biology framework in {Python}},
  year = {2018},
  journal = {BMC Bioinformatics},
  doi = {10.1186/s12859-018-2367-z}
}
```
