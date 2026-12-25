# BioEmu2

![BioEmu2 Banner](assets/banner.jpg)

**BioEmu2** is a biomolecular foundation model from Microsoft Research that predicts folded structures, samples equilibrium ensembles, and propagates biomolecular systems forward in time. It extends equilibrium emulation beyond single protein monomers to multi-component complexes containing proteins, nucleic acids, and small-molecule ligands.

BioEmu2 uses an all-atom diffusion-based score model with optional MSA, contact, and property steering to generate conformations from an approximate equilibrium distribution:

$$p_\theta(\mathbf{x}_0 \mid \text{seq}) \propto \exp\bigl(-\beta E_{\text{eff}}(\mathbf{x}_0, \text{seq})\bigr)$$

Its native trajectory export pairs a single-model PDBx/mmCIF topology file (coordinates in ångströms) with a compressed binary XTC coordinate series (stored in nanometers) for downstream structural analysis.

In enzyme discovery and engineering, BioEmu2 ensembles support exploring ligand-bound and multi-chain conformational states, inspecting active-site dynamics, and validating generated trajectory exports before free-energy or interaction profiling.

**In ZymeKit:** This wrapper is a trajectory reader and validator only: it inspects an existing inline PDBx/mmCIF topology and Base64-encoded binary XTC trajectory on CPU using Biotite and MDTraj, verifies every frame's completeness and finite coordinates, and reports atom and frame counts, strided Cartesian bounds, and the maximum first-frame difference against the topology. It performs no BioEmu2 model inference or conformational sampling.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run bioemu2 --example
python zymekit.py run bioemu2 --file tools/molecular_modeling/conformational_dynamics/bioemu2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/molecular_modeling/conformational_dynamics/bioemu2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

The full BioEmu2 runtime is not installed by default. Its original package manifest specifies Python 3.12 or newer and additional scientific dependencies. The reader and its tests require none of those model-specific components.

- **Atom count mismatch**. Supply the topology from the same export and check whether alternate-location rows were removed from one file.
- **Truncated XTC coordinates**. Check the complete binary against its source. Base64 must contain the entire file without line breaks.
- **Import failure**. Point `PYTHON_BIN` at an environment with the three reader packages and run `./install.sh --check`. A package listing alone cannot verify that its compiled modules load.

## Sources & Citation

**Source**:
- https://github.com/microsoft/bioemu2
- https://huggingface.co/microsoft/bioemu2

**License**: MIT

**Citation**:
```bibtex
@misc{bioemu2,
  author = {{Microsoft Research}},
  title = {{BioEmu2}: A foundation model for biomolecular structure and dynamics},
  howpublished = {\url{https://github.com/microsoft/bioemu2}},
  year = {2026}
}
```
