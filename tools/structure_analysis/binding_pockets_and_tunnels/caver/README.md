# CAVER

Detect and characterize protein tunnels and channels leading from a buried active site to the solvent. Upstream: [CAVER](https://github.com/loschmidt/caver).

## What It Does
- Accepts a PDB structure and starting-point coordinates/residues.
- Returns detected tunnel geometry, bottleneck radius, length, curvature, and priority scores.
- Use cases: enzyme access-tunnel discovery, bottleneck mutation design, and substrate/product egress analysis.

## How It Works
Constructs a Voronoi diagram of the protein atoms and searches for minimum-cost paths from a user-defined starting point to the outer boundary. Tunnel cost penalizes narrow bottlenecks along the path radius $r(s)$.

$$c(p) = \int_p \frac{ds}{r(s)^n}$$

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
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("caver", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call caver --input tools/structure_analysis/binding_pockets_and_tunnels/caver/examples/request.json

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
Java CPU runtime. Verified on Linux x86-64 using an existing installation. Peak memory has not been measured.

Single snapshot only. This is a geometric summary without site selection, trajectories or biological transport predictions.

Some CAVER failures exit with code zero. This adapter checks for severe log entries, the completion line and the expected CSV header.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.caver.cz/
- https://www.caver.cz/fil/download/caver30/303/caver_3.0.3.zip
```

### License

```yaml
software: GPL-3.0-only (CAVER 3.0 license)
data: PDB 1UBI (CC0)
weights: None required
reference: https://www.caver.cz/
redistribution: Keep upstream notices and review dependency licenses.
```

### Citation

```bibtex
@misc{caver,
  title = {CAVER},
  howpublished = {\url{https://www.caver.cz/}}
}
```
