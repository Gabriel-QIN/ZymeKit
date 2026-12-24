# InterProScan report reader

![InterProScan Banner](assets/banner.jpg)

Count match locations by analysis in a protein TSV export. Original repository: <https://github.com/ebi-pf-team/interproscan6>.

## What It Does

InterProScan combines signature predictions from multiple member databases—including Pfam, PANTHER, SUPERFAMILY, and PRINTS—to assign protein domains, families, and functional sites in a unified TSV format. Reviewing per-database hit counts helps researchers assess annotation breadth and signature redundancy across large protein sets.

This toolkit summarizes match locations from an existing InterProScan protein TSV export, grouping hits by member analysis and deduplicating sequence IDs and integrated InterPro entries. Only the report reader is integrated; InterProScan itself is not invoked.

**Scientific use cases:**

Measure how strongly each member database contributes to a completed InterProScan run, isolate hits linked to integrated InterPro entries, and audit match counts before importing annotations into downstream pipelines.

- **Inputs:** `report`, `analysis`, `integrated_only`.

- **Outputs:** `rows_read`, `matches`, `sequence_count`, `entry_count`, `by_analysis`.

## How It Works

The reader filters rows by optional `analysis` name and `integrated_only` flag, counting each individual signature match location separately in `matches` and `by_analysis`. After filtering, unique protein identifiers and integrated InterPro entry accessions are deduplicated to compute `sequence_count` and `entry_count`.

## Installation & Model Weights

Run `./install.sh` to reuse a compatible Python or set `TOOL_PREFIX` to select a dedicated Conda environment. A selected prefix takes precedence over `PYTHON_BIN`. The installer tests existing environments without changing them. Set `HTTPS_PROXY` or `https_proxy` before downloading packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-interproscan-reader"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

`--check` only runs the version and reader tests. To check a different interpreter, unset `TOOL_PREFIX` and run `PYTHON_BIN=python3 ./install.sh --check`.

### Model Weights & Assets

Python 3.10+. Tested with python=3.13 and Python standard library only. No model or database is loaded.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("interproscan", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run interproscan --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/interproscan
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `report` | `string` | Yes | `—` | Tab-separated match locations without a header. |
| `analysis` | `string` | No | `''` | Exact member name in column 4, up to 100 characters. Empty selects all. |
| `integrated_only` | `boolean` | No | `False` | Require an InterPro accession in column 12. |

| Output Field | Type | Description |
|---|---|---|
| `rows_read` | `integer` |  |
| `matches` | `integer` |  |
| `sequence_count` | `integer` |  |
| `entry_count` | `integer` |  |
| `by_analysis` | `object` |  |

## Limitations & Troubleshooting

**Hardware:** CPU only. Tested on Linux x86_64. The report is held in memory.

Accepts 11, 13, 14 or 15 columns with 1-based inclusive positions. No scan, MD5 recomputation or Nextflow execution. Example rows are illustrative parser inputs. No original inference is claimed.

**Troubleshooting:**

For a location error, compare the start and end in columns 7 and 8 with the length in column 3. Row numbers include comment lines. The reader removes one initial UTF-8 BOM before counting distinct identifiers.

## Sources, License, and Citation

### Sources

```yaml
format: docs/output.md, TSV section
source: https://github.com/ebi-pf-team/interproscan6
version: 6.0.3.0
```

### License

```yaml
data: Use authorized reports only.
redistribution: Review original terms before redistribution.
reference: https://github.com/ebi-pf-team/interproscan6
weights: unused
```

### Citation

```bibtex
@misc{interproscan,
  title = {InterProScan 6.0.3.0},
  howpublished = {\url{https://github.com/ebi-pf-team/interproscan6}}
}
```
