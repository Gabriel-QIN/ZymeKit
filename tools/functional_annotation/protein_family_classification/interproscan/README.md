# InterProScan

![InterProScan Banner](assets/banner.jpg)

**InterProScan** is a protein sequence analysis framework that integrates predictive signatures from multiple member databases—including Pfam, PANTHER, SUPERFAMILY, and PRINTS—to classify protein domains, families, and functional sites in a unified format.

In a full InterProScan run, query protein sequences are scanned in parallel against profile hidden Markov models, position-specific scoring matrices, and pattern libraries from participating databases, mapping individual signature hits onto integrated InterPro entries and Gene Ontology terms in a standardized tab-separated report.

In enzyme discovery and engineering, InterProScan is used to delineate multi-domain architectures, cross-check domain assignments across complementary signature databases, and audit annotation coverage before selecting candidate enzymes for downstream characterization.

**In ZymeKit:** The registered schema and default interface summarize match locations from an existing InterProScan protein TSV export—filtering by optional `analysis` name and `integrated_only` flag to return `rows_read`, `matches`, `by_analysis`, and deduplicated sequence and InterPro entry counts without invoking InterProScan. Standalone Python usage in `api.py` also includes an optional `scan` function to run InterProScan 6 via Nextflow and Singularity when local runtime assets are configured.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run interproscan --example
python zymekit.py run interproscan --file tools/functional_annotation/protein_family_classification/interproscan/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/protein_family_classification/interproscan
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/ebi-pf-team/interproscan6
- https://www.ebi.ac.uk/interpro/
- https://doi.org/10.1093/bioinformatics/btu031

**Citation**:
```bibtex
@article{jones2014interproscan,
  author = {Jones, Philip and Binns, David and Chang, Hsin-Yu and Fraser, Matthew and Li, Weizhong and McAnulla, Craig and McWilliam, Hamish and Maslen, John and Mitchell, Alex and Nuka, Gift and Pesseat, Sebastien and Quinn, Antony F. and Sangrador-Vegas, Amaia and Scheremetjew, Maxim and Yong, Siew-Yit and Lopez, Rodrigo and Hunter, Sarah},
  title = {{InterProScan} 5: genome-scale protein function classification},
  journal = {Bioinformatics},
  year = {2014},
  volume = {30},
  number = {9},
  pages = {1236--1240},
  doi = {10.1093/bioinformatics/btu031}
}
```
