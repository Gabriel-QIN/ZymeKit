# fpocket

![fpocket Banner](assets/banner.jpg)

Detect and summarize ligand-binding cavities in protein structures using Voronoi tessellation and alpha spheres.

## What It Does

**fpocket** is a fast, geometry-based cavity-detection package for identifying and summarizing potential ligand-binding pockets across protein 3D structures. Because it operates purely on atomic geometry without requiring known ligands or training labels, it has become a standard first-pass tool for rapid pocket counting, comparative volume surveys across conformational ensembles, and druggability triage in enzyme and target characterization.

**Supported operations in ZymeKit:**
- Accepts a single-model PDB coordinate string and a minimum $\alpha$-sphere threshold, and returns the atom count, detected pocket count, total $\alpha$-sphere count, and mean pocket volume ($\text{\AA}^3$).

**Scientific use cases:**
- Rapidly counting and sizing ligand-binding cavities in experimental or predicted enzyme structures.
- Surveying pocket volume changes across apo/holo pairs, mutants, or molecular dynamics snapshots.
- Triaging candidate cavities before running docking or machine-learning binding-site scorers.

## How It Works

fpocket computes a Voronoi tessellation of the protein's atomic coordinates to construct $\alpha$-spheres—empty spheres that are tangent to four protein atoms and contain no interior atoms. Spheres outside the radius window $r_{\min} \le r \le r_{\max}$ are discarded to reject overly tight cracks and flat open surfaces, and the remaining spheres are clustered spatially into candidate pockets. Each pocket is characterized by geometric and physicochemical descriptors $\mathbf{f}(P)$ (including volume and apolar density) to estimate druggability and summarize cavity size.

$$D(P) = \sigma\!\left(\mathbf{w}^\top \mathbf{f}(P) + b\right) \in [0, 1]$$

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
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("fpocket", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call fpocket --input tools/structure_analysis/binding_pockets_and_tunnels/fpocket/examples/request.json

# 3. Standalone api.py (from this tool directory)
python api.py < examples/request.json

# 4. Interactive notebook
jupyter notebook example.ipynb
```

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/Discngine/fpocket
- https://anaconda.org/conda-forge/fpocket
```

### License

```yaml
software: MIT (Conda package metadata)
data: PDB 1UBI (CC0)
weights: None required
reference: https://github.com/Discngine/fpocket
redistribution: Keep original notices and review dependency licenses.
```

### Citation

```bibtex
@misc{fpocket,
  title = {fpocket},
  howpublished = {\url{https://github.com/Discngine/fpocket}}
}
```
