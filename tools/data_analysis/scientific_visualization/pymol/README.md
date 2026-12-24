# PyMOL

Render static 3D molecular structure images headlessly using open-source PyMOL. Upstream repository: [PyMOL](https://github.com/schrodinger/pymol-open-source).

## What It Does
- Accepts a structure input and rendering options and outputs static image artifacts. Used for automated visualization of enzyme active-site pockets, mutation sites, and docked substrate poses in high-throughput pipelines.

## How It Works
Loads the molecular coordinates into a headless PyMOL session, applies cartoon/stick/surface representations and coloring rules, and ray-traces or draws the frame to an image file.

## Installation & Model Weights
- On Linux x86-64, verify an existing environment with `./install.sh --check`.
- Install into an isolated Conda environment (default `${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pymol}`):

```bash
cd tools/data_analysis/scientific_visualization/pymol
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-pymol}"
python test_api.py
```

- Set `HTTPS_PROXY` before creating a Conda environment or downloading packages if behind a proxy.
- Key CPU packages (`requirements.txt`): `gemmi==0.7.5`, `pymol-open-source==3.2.0a0.post5859`.
- No external model weights, remote API keys, or network services are required at runtime.

## Quickstart

### Python (`zyme_tools`)
```python
import json
from pathlib import Path
import zyme_tools

request = json.loads(Path("tools/data_analysis/scientific_visualization/pymol/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("pymol", **request)
print(result)
```

### CLI (`zyme_tools.py`)
```bash
python zyme_tools.py run pymol --input tools/data_analysis/scientific_visualization/pymol/examples/request.json
```

### Standalone `api.py`
```bash
python tools/data_analysis/scientific_visualization/pymol/api.py < tools/data_analysis/scientific_visualization/pymol/examples/request.json
```

### Notebook (`example.ipynb`)
Open `tools/data_analysis/scientific_visualization/pymol/example.ipynb` in Jupyter and run all cells using the tool environment.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | Yes | — | Inline ASCII PDB or single-block mmCIF text |
| `width` | `integer` | No | `800` | cmd.png width in pixels |
| `height` | `integer` | No | `600` | cmd.png height in pixels |
| `file_format` | `string` | No | `"pdb"` | Format of the coordinate text in pdb Choices: `pdb`, `mmcif`. |
| `style` | `string` | No | `"ball_and_stick"` | PyMOL representation Choices: `ball_and_stick`, `sticks`, `spheres`. |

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
- https://github.com/schrodinger/pymol-open-source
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
  pymol-open-source:
    license: See distribution license
    version: 3.2.0a0.post5859
redistribution: Review upstream terms before distributing.
reference: https://github.com/schrodinger/pymol-open-source
software: See installed distribution metadata. Confirm the upstream license for release.
weights: unverified
```

### Citation

```bibtex
@misc{pymol,
  title = {PyMOL},
  howpublished = {\url{https://github.com/schrodinger/pymol-open-source}}
}
```
