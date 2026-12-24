# PLIP

Count sites and interactions in a PLIP XML report for one existing PDB model.

## What It Does

PLIP (Protein–Ligand Interaction Profiler) automatically detects and classifies non-covalent interactions—including hydrogen bonds, hydrophobic contacts, salt bridges, $\pi$-stacking, $\pi$-cation interactions, and metal coordination—in 3D protein–ligand complexes. It is widely used to compare binding modes across crystal structures, docked poses, and designed enzyme–substrate models.

In ZymeKit, this standalone API runs PLIP locally on a single requested model from an existing PDB file and summarizes binding-site counts, interaction totals, and XML report metadata.

**Scientific use cases:**
- Checking binding-site counts, interaction-type totals, and report metadata for an existing protein–ligand complex model.

## How It Works

The adapter first verifies that the requested model number exists in the input PDB, executes PLIP to generate a local XML interaction report, confirms the reported model identifier matches, and aggregates site and interaction counts.

### Geometric non-covalent interaction criteria

PLIP detects non-covalent protein-ligand contacts from 3D coordinates using distance and angular thresholds. For a hydrogen bond between donor $D$, hydrogen $H$, and acceptor $A$:

$$d(D, A) \le d_{\max}, \qquad \theta(D\text{--}H\text{--}A) = \arccos\!\left(\frac{\mathbf{v}_{HD}\cdot\mathbf{v}_{HA}}{\|\mathbf{v}_{HD}\|\,\|\mathbf{v}_{HA}\|}\right) \ge \theta_{\min}$$

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to test the active interpreter offline. Use `PYTHON_BIN` to select an existing interpreter. An explicit `TOOL_PREFIX` takes precedence and must contain Python for a check. Relative paths resolve from the calling directory.

To create a dedicated environment, set `HTTPS_PROXY` when downloading packages. The installer reuses an existing environment and runs the [regression test](test_api.py).

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-plip"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

The CPU example was checked with PLIP 3.0.1, Python 3.10.14.

The [requirements file](requirements.txt) contains Conda Forge specifications for `conda create --file`. Use the supplied installer to resolve them.

The Conda specification pins Open Babel 3.1.1 alongside PLIP. The XML reader returns counts for the supplied coordinates.

plip==3.0.1 and plip on PATH. No separate data directory is required.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/molecular_interactions/plip/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("plip", **req)
```

```bash
python zymekit.py run plip --input tools/molecular_modeling/molecular_interactions/plip/examples/request.json
```

```bash
cd tools/molecular_modeling/molecular_interactions/plip
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[View the Python input](example.py) · [View the JSON request](examples/request.json)

The bundled [1UBI PDB file](examples/1ubi.pdb) contains ubiquitin from [RCSB PDB](https://www.rcsb.org/structure/1UBI), with Cartesian coordinates in ångströms.

The bundled file has no recognized ligand. Both totals are zero and the reported model is the string `"1"`.

```python
from api import run
from example import request

result = run(**request)
assert result["binding_sites"] == result["interaction_count"] == 0
```

Run `python example.py` to print the result or `python api.py < examples/request.json` to see the full response.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb` | `string` | yes | `—` | Inline ASCII PDB text. Multiple models must have distinct numbers. |
| `timeout` | `integer` | no | `60` | Maximum seconds per native command. |
| `model` | `integer` | no | `1` | PDB model serial passed to --model. A file without MODEL blocks contains model 1. |
| `max_threads` | `integer` | no | `1` | Maximum concurrent site analyses passed to --maxthreads. |

| Output Field | Type | Description |
|---|---|---|
| `version` | `string` | PLIP version string in the XML report. |
| `model` | `string` | PDB model serial recorded by PLIP. |
| `binding_sites` | `integer` | Number of bindingsite elements. |
| `interaction_count` | `integer` | Number of interaction records across all reported sites. |

## Limitations & Troubleshooting

The result contains totals only. A zero count is valid for a complete report.

If the requested model is absent, inspect the MODEL records for the actual serial. For the bundled file use `model=1`. Check the [schema](schema.json) and run `./install.sh --check` to verify the local installation.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/pharmai/plip
```

### License

```yaml
data: 1UBI under the wwPDB CC0 data policy.
redistribution: Review original terms before distributing.
reference: https://github.com/pharmai/plip
software: GPL-2.0-only
weights: Not used
```

### Citation

```bibtex
@misc{plip,
  title = {PLIP},
  howpublished = {\url{https://github.com/pharmai/plip}}
}
```
