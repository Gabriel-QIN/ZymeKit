# Mol*

Generate an interactive Mol* 3D molecular structure viewer HTML artifact from structure data.

## What It Does

Mol* (MolStar) is a modern, WebGL-accelerated molecular visualization toolkit widely used by the PDB and structural biology community for interactive exploration of macromolecular complexes. Because it runs directly in the browser without requiring a desktop installation, it is ideal for inspecting predicted models, active sites, and ligand contacts in automated analysis reports.

In ZymeKit, the standalone API accepts molecular structure input and rendering options and exports a standalone interactive Mol* HTML viewer artifact.

**Scientific use cases:**
- Exploring enzyme active sites, docked ligands, and predicted protein structures interactively in a browser-based 3D canvas.
- Embedding self-contained structure viewers into shareable engineering summaries and notebooks.

## How It Works

The adapter serializes the supplied molecular structure payload together with the chosen representation and camera configuration into a self-contained HTML document powered by Mol*, preserving default framing and rendering settings for immediate interactive viewing.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-molstar}`):

```bash
cd tools/data_analysis/scientific_visualization/molstar
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-molstar}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `gemmi==0.7.5`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zymekit`)
```python
import json
from pathlib import Path
import zymekit

request = json.loads(Path("tools/data_analysis/scientific_visualization/molstar/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("molstar", **request)
print(result)
```

### CLI (`zymekit.py`)
```bash
python zymekit.py run molstar --input tools/data_analysis/scientific_visualization/molstar/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/scientific_visualization/molstar/api.py < tools/data_analysis/scientific_visualization/molstar/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/scientific_visualization/molstar/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | Yes | — | Inline ASCII PDB or single-block mmCIF text |
| `file_format` | `string` | No | `"pdb"` | Format of the coordinate text in pdb Choices: `pdb`, `mmcif`. |
| `show_controls` | `boolean` | No | `false` | Show the viewer control panel |
| `show_sequence` | `boolean` | No | `false` | Show the sequence panel |

| Output Field | Type | Description |
|---|---|---|
| `file` | `string` | Created artifact path |

## Limitations & Troubleshooting
- Inputs must conform to `schema.json` (types, dimensions, bounds, and enums); invalid inputs raise a validation error.
- Use `./install.sh --check` to verify the active interpreter and pinned dependencies.
- Keep `examples/request.json` and `test_api.py` intact when validating local installations.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://molstar.org/
```

### License

```yaml
data: >-
  The deposited 1UBI coordinates are available under CC0. The JSON request
  embeds the PDB file. Gemmi 0.7.5 converted that file to PDBx/mmCIF.
data_source: https://www.rcsb.org/structure/1UBI
data_policy: https://www.wwpdb.org/about/usage-policies
installed_distributions:
  gemmi:
    license: MPL-2.0
    version: 0.7.5
redistribution: Review original terms before distributing.
reference: https://molstar.org/
software: See installed distribution metadata. Confirm the original license for release.
weights: unverified
```

### Citation

```bibtex
@misc{molstar,
  title = {Mol*},
  howpublished = {\url{https://molstar.org/}}
}
```
