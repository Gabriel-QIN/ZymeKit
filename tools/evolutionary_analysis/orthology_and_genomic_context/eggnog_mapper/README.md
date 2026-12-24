# eggNOG-mapper report reader

Measure field completeness in an existing eggNOG-mapper annotations file.

## What It Does

Measure field completeness in an existing eggNOG-mapper annotations file. Only the report reader is integrated.

Compare completeness across exported fields.

## How It Works

The installed SDK supplies the expected column order. Blank values and hyphens count as missing.

## Installation & Model Weights

Run `./install.sh` to reuse a compatible Python or set `TOOL_PREFIX` to select a dedicated Conda environment. A selected prefix takes precedence over `PYTHON_BIN`. The installer tests existing environments without changing them. Set `HTTPS_PROXY` or `https_proxy` before downloading packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-eggnog_mapper-reader"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

`--check` only runs the version and reader tests. To check a different interpreter, unset `TOOL_PREFIX` and run `PYTHON_BIN=python3 ./install.sh --check`.

Python 3.10+. The CPU check used Python 3.10 and the Bioconda eggnog-mapper 2.1.15 package. No model or database is loaded.

## Quickstart

Run via the unified `zyme_tools` Python API, the `zyme_tools.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zyme_tools

req = json.loads(Path("tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/examples/request.json").read_text(encoding="utf-8"))
result = zyme_tools.run("eggnog_mapper", **req)
```

```bash
python zyme_tools.py run eggnog_mapper --input tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/examples/request.json
```

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

Open [annotations.tsv](examples/annotations.tsv). Keep the #query header, tab separators and dash placeholders in the eggNOG-mapper export. The example passes the file contents as `report`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

One of two example rows has a description. Both rows lack GO values. The reader accepts an optional UTF-8 BOM, LF or CRLF line endings, blank lines and `##` comments. Use unique query IDs without outer whitespace. A header-only report yields zeros. The optional final md5 field is accepted without verifying the checksum.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `report` | `string` | yes | `—` | Tab-separated .emapper.annotations text with a #query header and optional md5 column. |
| `field` | `string` | no | `'Description'` | Column to count. Choose Description, GOs, EC, Preferred_name or PFAMs. |
| `include_all_fields` | `boolean` | no | `False` | Also count nonempty values for all five supported fields in one pass. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `inference_executed` | `boolean` |  |
| `field` | `string` |  |
| `populated_by_field` | `object` |  |
| `queries` | `integer` |  |
| `populated` | `integer` |  |
| `missing` | `integer` |  |

## Limitations & Troubleshooting

The local eggnog.db database is absent. This reader does not execute annotation or search. Field presence alone does not verify correctness. Example rows are illustrative parser inputs. No upstream inference is claimed.

Restore the original 2.1 header if a spreadsheet reordered columns.

## Sources, License, and Citation

### Sources

```yaml
format: eggnogmapper.annotation.output.ANNOTATIONS_WHOLE_HEADER
source: https://github.com/eggnogdb/eggnog-mapper
version: 2.1.15
```

### License

```yaml
data: Use authorized reports only.
redistribution: Review upstream terms before redistribution.
reference: https://github.com/eggnogdb/eggnog-mapper
upstream: AGPL-3.0-only
weights: unused
```

### Citation

```bibtex
@misc{eggnog_mapper,
  title = {eggNOG-mapper 2.1.15},
  howpublished = {\url{https://github.com/eggnogdb/eggnog-mapper}}
}
```
