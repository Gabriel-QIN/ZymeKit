# fpocket

![fpocket Banner](assets/banner.jpg)

**fpocket** is a fast, geometry-based cavity-detection package for identifying, sizing, and ranking potential ligand-binding pockets in protein 3D structures. Because it relies purely on atomic coordinates without requiring bound ligands or training labels, it serves as a standard first-pass tool for pocket counting, volume comparisons across conformational ensembles, and druggability triage.

fpocket computes a Voronoi tessellation of the protein's atomic coordinates to construct $\alpha$-spheres—empty spheres tangent to four protein atoms containing no interior atoms—and filters out spheres outside a configured radius window to reject overly tight cracks and flat surfaces. Remaining $\alpha$-spheres are spatially clustered into candidate pockets, and each pocket's geometric and physicochemical descriptors $\mathbf{f}(P)$ (including volume, SASA, and hydrophobicity) are combined to score druggability:

$$D(P) = \sigma\!\left(\mathbf{w}^\top \mathbf{f}(P) + b\right) \in [0, 1]$$

In enzyme discovery and engineering, fpocket is used to detect and size active-site and allosteric cavities in experimental or predicted enzyme structures, track pocket volume changes across *apo*/*holo* pairs, mutants, or molecular dynamics snapshots, and triage cavities prior to docking or machine-learning pocket scoring.

**In ZymeKit:** This wrapper runs local `fpocket` on one inline PDB model with a configurable `min_spheres` threshold (default `15`) and returns `atom_count`, `pocket_count`, `alpha_sphere_count`, `mean_volume_a3`, and ranked `pockets` with `score`, `druggability_score`, `volume_a3`, `total_sasa_a2`, `hydrophobicity_score`, `center`, and `lining_residues`.

## Installation & Model Weights
With `TOOL_PREFIX` set, both `bash install.sh` and `bash install.sh --check` use Python and `fpocket` from that prefix. Relative prefixes resolve from the calling directory. Existing prefixes are checked without package downloads. Use a new prefix for installation if dependencies are missing. Without a prefix, `--check` uses `PYTHON_BIN` and finds `fpocket` on `PATH`.

Put fpocket on PATH. With no binary, set HTTPS_PROXY and run `bash install.sh` to create a Conda prefix with fpocket 4.2.2 and Python 3.11. Activate `$HOME/.conda/envs/enzyme-fpocket` or your chosen TOOL_PREFIX.

From this directory, verify the selected runtime and run the example.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

The tested conda-forge package is 4.2.2. Its help banner reads 4.0. Python 3.10 or later uses only the standard library. This operation needs no model weights or database.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run fpocket --example
python zymekit.py run fpocket --file tools/structure_analysis/binding_pockets_and_tunnels/fpocket/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/binding_pockets_and_tunnels/fpocket
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | See `schema.json` |

| Output Field | Type | Description |
|---|---|---|
| `result` | object | Tool-specific result payload; see `schema.json` |

## Limitations & Troubleshooting
CPU only. Verified on Linux x86-64 using an existing installation. Peak memory has not been measured.

Only ATOM records are used. No pocket coordinates, residue assignments or rankings are returned.

An empty report is accepted when the native log confirms no pockets and no cavity files remain. Multiple MODEL blocks are rejected.

## Sources & Citation

**Source**:
- https://github.com/Discngine/fpocket
- https://anaconda.org/conda-forge/fpocket

**License**: MIT

**Citation**:
```bibtex
@misc{fpocket,
  title = {fpocket},
  howpublished = {\url{https://github.com/Discngine/fpocket}}
}
```
