# EFI-GNT neighborhood counts

Count the observations already supplied for each neighborhood record, preserving input order and repeated observations.

## What It Does

The Enzyme Function Initiative Genome Neighborhood Tool (EFI-GNT) extracts flanking genes around sequences from a sequence similarity network (SSN) to reveal conserved operons, co-regulated pathways, and functional context. Genome neighborhood conservation frequently provides decisive clues when sequence homology alone cannot resolve substrate specificity.

This toolkit reads supplied neighborhood records through the official EFI-GNT SQLite GND reader and counts the observations associated with each item, preserving input order and repeated observations.

Verify observation counts in small genome neighborhood tables or confirm that empty neighborhoods remain visible during export and downstream parsing.

## How It Works

The [reader script](reader.pl) inserts supplied records into an isolated SQLite database using the official GND schema and bound parameters, then queries neighbor IDs by item ID through `EFI::GNT::GND::Reader`. The Python API invokes Perl directly and parses its JSON output.

### Genome neighborhood co-occurrence

For each query gene $i$ belonging to SSN cluster $c$ and window size $\pm W$ flanking ORFs, EFI-GNT measures the co-occurrence frequency of neighboring protein family $f$:

$$p(f \mid c, W) = \frac{1}{|c|} \sum_{i \in c} \mathbf{1}\!\left[f \in \mathcal{N}_W(i)\right]$$

where $\mathcal{N}_W(i)$ denotes the set of protein families within $W$ ORFs of gene $i$.

## Installation & Model Weights

Use Linux x86_64 with Conda, Bash, curl, tar and sha256sum. Run from this directory and set HTTPS_PROXY for downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-efi_gnt"
./install.sh
export PYTHON_BIN="$TOOL_PREFIX/bin/python"
./install.sh --check
```

For a prepared environment, run only `./install.sh --check`. It uses `$TOOL_PREFIX/bin/python` when the prefix is set, otherwise `PYTHON_BIN` or the active `python`. The check runs the bundled tests offline. Relative paths for `TOOL_PREFIX` and `SOURCE_ARCHIVE` start in the caller's working directory. Installation adds missing source files and leaves existing files in place.

The [Conda package list](requirements.txt) specifies Python 3.10, Perl, DBI, the SQLite driver and JSON support. The installer extracts GND Reader, Schema and Sequence Type modules to `opt/evolution/EST/lib` under the prefix. No model weights or external database are required.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("efi_gnt", **req)
```

```bash
python zymekit.py run efi_gnt --input tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt/examples/request.json
```

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/efi_gnt
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

[neighborhoods.json](examples/neighborhoods.json) contains a UTF-8 JSON array
of records. Each `item_id` has its own `neighbors` array. Preserve repeated
observations and use `[]` for an empty neighborhood. In these illustrative
records A has two neighbors and D has none. The example passes the entire
array as `records`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
"$PYTHON_BIN" example.py
"$PYTHON_BIN" api.py < examples/request.json
```

```python
from api import run
from example import request

result = run(**request, timeout=10)
assert result["records"] == [
    {"item_id": "A", "neighbor_count": 2},
    {"item_id": "D", "neighbor_count": 0},
]
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `records` | `array` | yes | `—` | GND records in the original order. No sequence or database lookup. |
| `timeout` | `integer` | no | `30` | Perl reader timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `records` | `array` |  |

## Limitations & Troubleshooting

This summary cannot infer new neighbors, search genomes or handle tables larger than the documented limits. Duplicate neighbor IDs count as separate observations.

For Perl module errors, verify that the prefix contains DBI and DBD::SQLite. If the reader fails to load, check that reader.pl was copied with api.py and the prefix contains the pinned modules.

## Sources, License, and Citation

### Sources

```yaml
official: https://efi.igb.illinois.edu/efi-gnt/
source: https://github.com/EnzymeFunctionInitiative/EST/tree/8d14bd156d53137e0ea8ca8a39a8f98791caefcf
revision: 8d14bd156d53137e0ea8ca8a39a8f98791caefcf
author: Enzyme Function Initiative, University of Illinois
source_type: official
```

### License

```yaml
code:
  spdx: GPL-3.0-only
  url: https://github.com/EnzymeFunctionInitiative/EST/blob/8d14bd156d53137e0ea8ca8a39a8f98791caefcf/LICENSE
  attribution_required: true
  commercial_use: subject to GPLv3
  redistribution: subject to GPLv3
weights: none
database: No external database bundled
third_party:
  Conda: See conda-meta for package licenses
```

### Citation

```bibtex
@misc{efi_gnt,
  author = {{Enzyme Function Initiative, University of Illinois}},
  title = {{EFI-GNT software}},
  howpublished = {\url{https://efi.igb.illinois.edu/efi-gnt/}},
  note = {Software snapshot 8d14bd156d53137e0ea8ca8a39a8f98791caefcf}
}
```
