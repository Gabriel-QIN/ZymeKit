# EFI-EST network density

![EFI-EST Banner](assets/banner.jpg)

**EFI-EST** (Enzyme Function Initiative – Enzyme Similarity Tool) constructs Sequence Similarity Networks (SSNs) for large protein families. Using all-by-all BLAST comparisons on Pfam/InterPro families or custom sequence sets, it builds nodes and edges filtered by alignment score or E-value thresholds, partitioning large superfamilies into putative isofunctional clusters.

Resulting SSNs can be explored interactively in Cytoscape, making EFI-EST a staple tool for large-scale enzyme discovery and classification.

## Installation & Model Weights

Use Linux x86_64 with Conda, Bash, curl, tar and sha256sum. Run from this directory. Set HTTPS_PROXY for downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-efi_est"
./install.sh
export PYTHON_BIN="$TOOL_PREFIX/bin/python"
./install.sh --check
```

For a prepared environment, run only `./install.sh --check`. It uses `$TOOL_PREFIX/bin/python` when the prefix is set, otherwise `PYTHON_BIN` or the active `python`. The check runs the bundled tests offline. Relative paths for `TOOL_PREFIX` and `SOURCE_ARCHIVE` start in the caller's working directory. Installation adds missing source files and leaves existing files in place.

The [Conda package list](requirements.txt) selects Python 3.10. Only the statistics source file is installed under `opt/evolution/EST/lib/pyEFI/pyEFI` in the prefix. There are no weights, reference databases or plotting dependencies.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/sequence_similarity_networks/efi_est/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("efi_est", **req)
```

```bash
python zymekit.py run efi_est --input tools/evolutionary_analysis/sequence_similarity_networks/efi_est/examples/request.json
```

```bash
cd tools/evolutionary_analysis/sequence_similarity_networks/efi_est
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

This operation accepts two integer counts directly. For the path A–B–C–D,
supply four nodes and three edges. The six possible undirected pairs give a
density of 3/6. No adjacency file is needed. Count each edge once and include
isolated nodes in the node total.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run

assert run(nodes=4, edges=3) == {"density": 0.5}
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `nodes` | `integer` | yes | `—` | Number of nodes in one undirected simple SSN. |
| `edges` | `integer` | yes | `—` | Unique unordered edges, excluding self loops. |

| Output Field | Type | Description |
|---|---|---|
| `density` | `number` | Dimensionless EFI convergence ratio, edges divided by possible unordered pairs. Higher means denser. |

## Limitations & Troubleshooting

The calculation assumes a simple graph without loops, parallel edges or direction. It cannot verify that these conditions hold given only totals. This package does not construct networks or search sequences.

If a graph has too many edges, check for duplicated pairs and loops. If Python cannot locate statistics.py, check that the interpreter uses the same prefix as the installer.

## Sources & Citation

**Source**:
- https://efi.igb.illinois.edu/efi-est/
- https://github.com/EnzymeFunctionInitiative/EST/tree/8d14bd156d53137e0ea8ca8a39a8f98791caefcf

**License**: spdx: GPL-3.0-only

**Citation**:
```bibtex
@misc{efi_est,
  author = {{Enzyme Function Initiative, University of Illinois}},
  title = {{EFI-EST software}},
  howpublished = {\url{https://efi.igb.illinois.edu/efi-est/}},
  note = {Software snapshot 8d14bd156d53137e0ea8ca8a39a8f98791caefcf}
}
```
