# dbCAN

![dbCAN Banner](assets/banner.jpg)

**dbCAN** is an automated annotation pipeline for identifying and classifying carbohydrate-active enzymes (CAZymes) into standardized CAZy families and subfamilies from protein sequences.

dbCAN combines complementary annotation methods—including HMMER profile searches against curated CAZyme domain HMMs, DIAMOND sequence homology searches, and dbCAN_sub substrate-informed subfamily profiling—and aggregates per-gene consensus calls in a unified `overview.tsv` summary table.

In enzyme discovery and engineering, dbCAN enables genome- and metagenome-scale discovery of glycoside hydrolases, polysaccharide lyases, carbohydrate esterases, and auxiliary-activity enzymes, as well as filtering candidate hits by multi-tool consensus support.

**In ZymeKit:** This wrapper runs local `run_dbcan` CAZyme annotation on a supplied protein FASTA input (`operation="annotate"`, default, with configurable `methods`, `min_tools`, and `threads`) and also supports `operation="inspect_report"` to summarize consensus family counts from an existing `overview.tsv` report.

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

The reader runs on Python 3.10 or newer using only the standard library. A fresh Conda installation selects Python 3.13. It reads the supplied table in memory without installing the original pipeline, fetching databases or loading a model.

For an optional comparison in an existing environment with dbCAN 5.2.9, run the following from this directory. The [reference check](test_api.py) compares the bundled report and a multi-domain table with the original `ReadOverView` reader at each threshold from 0 through 3.

```bash
python -c 'from test_api import check_sdk_parity; check_sdk_parity()'
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run dbcan --example
python zymekit.py run dbcan --file tools/functional_annotation/protein_family_classification/dbcan/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/dbcan
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

Does not perform a sequence scan, substrate analysis or database search. Family and subfamily labels remain distinct. Example rows are illustrative parser inputs. No original inference is claimed.

**Troubleshooting:**

For a header error, include Gene ID, EC#, dbCAN_hmm, dbCAN_sub, DIAMOND and #ofTools.

## Sources & Citation

**Source**:
- https://github.com/bcb-unl/run_dbcan_new
- https://doi.org/10.1093/nar/gkad328

**Citation**:
```bibtex
@article{zheng2023dbcan3,
  author = {Zheng, Jinfang and Ge, Qiwei and Yan, Yuchen and Zhang, Xinpeng and Huang, Le and Yin, Yanbin},
  title = {{dbCAN3}: automated carbohydrate-active enzyme and substrate annotation},
  journal = {Nucleic Acids Research},
  year = {2023},
  volume = {51},
  number = {W1},
  pages = {W115--W121},
  doi = {10.1093/nar/gkad328}
}
```
