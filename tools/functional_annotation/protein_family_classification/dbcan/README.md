# dbCAN report reader

Run real dbCAN CAZyme annotation on protein FASTA or summarize an existing overview.tsv report. Upstream repository: <https://github.com/bcb-unl/run_dbcan_new>.

## What It Does

Count normalized family calls from an existing dbCAN overview table. Only the report reader is integrated.

**Scientific use cases:**

Inspect agreement and report coverage across completed runs.

- **Inputs:** `fasta`, `report`, `operation`, `min_tools`, `methods`, `threads`.

- **Outputs:** `operation`, `inference_executed`, `device`, `methods`, `overview_tsv`, `genes`, `selected`, `family_counts`.

## How It Works

The reader splits each evidence column on `+` and removes coordinate suffixes starting at `(`. Empty fields and a lone dash represent missing evidence. A gene contributes once per distinct family across its three evidence columns, even if a family occurs at several positions.

## Installation & Model Weights

Run `./install.sh` to reuse a compatible Python or set `TOOL_PREFIX` to select a dedicated Conda environment. A selected prefix takes precedence over `PYTHON_BIN`. The installer tests existing environments without changing them. Set `HTTPS_PROXY` or `https_proxy` before downloading packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-dbcan-reader"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

`--check` only runs the version and reader tests. To check a different interpreter, unset `TOOL_PREFIX` and run `PYTHON_BIN=python3 ./install.sh --check`.

### Model Weights & Assets

The reader runs on Python 3.10 or newer using only the standard library. A fresh Conda installation selects Python 3.13. It reads the supplied table in memory without installing the upstream pipeline, fetching databases or loading a model.

For an optional comparison in an existing environment with dbCAN 5.2.9, run the following from this directory. The [reference check](test_api.py) compares the bundled report and a multi-domain table with the upstream `ReadOverView` reader at each threshold from 0 through 3.

```bash
python -c 'from test_api import check_sdk_parity; check_sdk_parity()'
```

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("dbcan", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run dbcan --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/dbcan
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `fasta` | `string` | No | `''` | Protein FASTA input for operation=annotate. |
| `report` | `string` | No | `''` | dbCAN overview.tsv text for operation=inspect_report. |
| `operation` | `string` | No | `'annotate'` | Run dbCAN CAZyme annotation (default) or summarize an existing overview.tsv. |
| `min_tools` | `integer` | No | `1` | Minimum #ofTools support threshold. |
| `methods` | `string` | No | `'diamond'` | dbCAN search methods (e.g. 'diamond', 'hmm', 'dbCAN_sub', or comma-separated). |
| `threads` | `integer` | No | `2` | Number of CPU threads for dbCAN. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `methods` | `string` |  |
| `overview_tsv` | `string` |  |
| `genes` | `integer` |  |
| `selected` | `integer` |  |
| `family_counts` | `object` |  |

## Limitations & Troubleshooting

**Hardware:** CPU only. Tested on Linux x86_64. The report is held in memory.

Does not perform a sequence scan, substrate analysis or database search. Family and subfamily labels remain distinct. Example rows are illustrative parser inputs. No upstream inference is claimed.

**Troubleshooting:**

For a header error, include Gene ID, EC#, dbCAN_hmm, dbCAN_sub, DIAMOND and #ofTools.

## Sources, License, and Citation

### Sources

```yaml
format: dbcan.utils.utils.ReadOverView and dbcan.constants.OverviewGenerator_constants
source: https://github.com/bcb-unl/run_dbcan_new
version: 5.2.9
```

### License

```yaml
data: Use authorized reports only.
redistribution: Review upstream terms before redistribution.
reference: https://github.com/bcb-unl/run_dbcan_new
upstream: GPL-3.0
weights: unused
```

### Citation

```bibtex
@misc{dbcan,
  title = {dbCAN 5.2.9},
  howpublished = {\url{https://github.com/bcb-unl/run_dbcan_new}}
}
```
