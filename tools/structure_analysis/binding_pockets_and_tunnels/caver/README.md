# CAVER

![CAVER Banner](assets/banner.jpg)

**CAVER** is a geometric analysis tool for detecting and characterizing internal tunnels and channels that connect buried protein cavities to the bulk solvent. By locating narrow constrictions along accessible transport pathways, it reveals structural bottlenecks governing substrate entry, product release, cofactor access, and solvent exclusion.

CAVER approximates protein atoms as hard spheres and builds a 3D Voronoi diagram whose edges represent maximal-clearance pathways winding through empty space inside the protein interior. Starting from a specified active-site origin, it runs a shortest-path search outward to the solvent boundary using an edge cost that heavily penalizes narrow constrictions along the local tunnel radius $r(s)$, then clusters and ranks tunnels by priority score, bottleneck radius, length, and curvature:

$$c(p) = \int_p \frac{ds}{r(s)^n}$$

In enzyme discovery and engineering, CAVER is used to discover substrate and product access tunnels leading from buried catalytic sites to the protein surface, pinpoint bottleneck-lining residues for rational tunnel-widening mutagenesis, and compare channel dimensions and curvature across homologous enzymes or conformational states.

**In ZymeKit:** This wrapper executes local CAVER 3.0.3 (`caver.jar` via Java) on one inline PDB frame (`pdb`) with configurable `starting_point_coordinates` (defaulting to the `ATOM` centroid), `include_hetero`, `probe_radius`, `shell_radius`, and `shell_depth`, returning `record_count`, `retained_tunnels`, `clusters`, `mean_length_a`, and ranked `tunnels` profiles.

## Installation & Model Weights
With `TOOL_PREFIX` set, both `bash install.sh` and `bash install.sh --check` use Python and `java` from that prefix. Relative prefixes resolve from the calling directory. Existing prefixes are checked without package downloads. Use a new prefix for installation if dependencies are missing. Without a prefix, `--check` uses `PYTHON_BIN` and finds `java` on `PATH`.

Set `CAVER_DATA` to the folder containing caver.jar and lib/. With no local copy, set `CAVER_ARCHIVE` to the official 3.0.3 zip and `CAVER_DATA` to a new directory. Run `bash install.sh` to verify the archive digest and extract it there. If Java is missing, set HTTPS_PROXY for the OpenJDK 8 Conda installation and activate the resulting prefix.

From this directory, verify the selected runtime and run the example.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

The tested 3.0.3 archive identifies itself as 3.01 in readme.txt. Its SHA-256 is `de9c4372d714c95bb135b4a9b65bd8399ec7e0c2148906a4304a13bc06b2f14a`. The runtime used OpenJDK 8. Python 3.10 or later uses only the standard library. This operation needs no model weights or database.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run caver --example
python zymekit.py run caver --file tools/structure_analysis/binding_pockets_and_tunnels/caver/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/binding_pockets_and_tunnels/caver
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
Java CPU runtime. Verified on Linux x86-64 using an existing installation. Peak memory has not been measured.

Single snapshot only. This is a geometric summary without site selection, trajectories or biological transport predictions.

Some CAVER failures exit with code zero. This adapter checks for severe log entries, the completion line and the expected CSV header.

## Sources & Citation

**Source**:
- https://www.caver.cz/

**License**: GPL-3.0-only

**Citation**:
```bibtex
@misc{caver,
  title = {CAVER},
  howpublished = {\url{https://www.caver.cz/}}
}
```
