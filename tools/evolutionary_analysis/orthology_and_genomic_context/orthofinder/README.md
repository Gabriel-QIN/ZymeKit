# OrthoFinder report reader

Validate group totals and summarize an existing OrthoFinder GeneCount table.

## What It Does

OrthoFinder infers phylogenetic orthogroups, rooted gene trees, and species trees across multiple proteomes by correcting reciprocal sequence-similarity scores for gene-length bias before clustering with MCL. Its `GeneCount` summary table provides a compact matrix of gene copy numbers per orthogroup across sampled species.

This toolkit validates group totals and summarizes an existing OrthoFinder `GeneCount` table. Only the report reader is integrated; full orthogroup inference is not executed.

Audit count-table integrity, measure species occupancy across orthogroups, and identify strict single-copy orthologs suitable for species-tree reconstruction or phylogenomic benchmarks.

## How It Works

The reader validates each orthogroup's declared total against the sum of its per-species columns. A species is counted as occupied whenever it has a positive count, and strict single-copy orthogroups are those containing exactly one gene in every species.

### Length-normalized sequence similarity for orthogroups

OrthoFinder removes gene-length bias from reciprocal BLAST bit scores $B_{ij}$ between genes of lengths $L_i$ and $L_j$ by fitting a power-law scaling in log-length space:

$$B'_{ij} = \frac{B_{ij}}{a\,(L_i L_j)^b}$$

The normalized graph is then clustered with MCL to infer orthogroups and construct rooted gene and species trees.

## Installation & Model Weights

Run `./install.sh` to reuse a compatible Python or set `TOOL_PREFIX` to select a dedicated Conda environment. A selected prefix takes precedence over `PYTHON_BIN`. The installer tests existing environments without changing them. Set `HTTPS_PROXY` or `https_proxy` before downloading packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-orthofinder-reader"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

`--check` only runs the version and reader tests. To check a different interpreter, unset `TOOL_PREFIX` and run `PYTHON_BIN=python3 ./install.sh --check`.

Python 3.10+. Tested with python=3.13 and Python standard library only. No model or database is loaded.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("orthofinder", **req)
```

```bash
python zymekit.py run orthofinder --input tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/examples/request.json
```

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

Open [Orthogroups.GeneCount.tsv](examples/Orthogroups.GeneCount.tsv). The TSV includes the orthogroup ID, one count per species and a Total column. The example passes the file contents as `report`.

[View the Python input](example.py) · [View the JSON request](examples/request.json)

```bash
python example.py
python api.py < examples/request.json
python test_api.py
```

One of the two groups has exactly one gene in each species. The example totals three genes in A and one in B.

The reader accepts UTF-8 text with an optional BOM and LF or CRLF line endings. Use unique, nonblank species and group names with no outer whitespace. Counts must use unsigned ASCII decimal digits. Every row total is checked, including rows outside the requested minimum occupancy. A header-only table produces zero groups and zero counts for each species.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `proteomes` | `object / null` | no | `—` | Mapping of species name to protein FASTA text for infer_orthogroups. |
| `report` | `string` | no | `''` | Orthogroups.GeneCount.tsv text when operation is inspect_report. |
| `operation` | `string` | no | `'infer_orthogroups'` | Run OrthoFinder inference (default) or validate an existing GeneCount TSV. |
| `min_species` | `integer` | no | `1` | Minimum occupied species, from 1 to the number of species. |
| `include_occupancy` | `boolean` | no | `False` | Count all input groups by number of occupied species before filtering. |
| `threads` | `integer` | no | `2` | Parallel search and analysis threads for OrthoFinder. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `species` | `array` |  |
| `orthogroup_list` | `array` |  |
| `orthogroups` | `integer` |  |
| `retained` | `integer` |  |
| `single_copy` | `integer` |  |
| `occupancy` | `array` | Element i counts groups with exactly i occupied species. |
| `genes_by_species` | `object` |  |

## Limitations & Troubleshooting

No orthology inference or tree reconstruction. Unassigned singleton genes are absent from this format. Example rows are illustrative parser inputs. No original inference is claimed.

For a total error, compare the sum of all species columns with the final column.

## Sources, License, and Citation

### Sources

```yaml
format: scripts_of/__main__.py, MCL.CreateOrthogroupTable
source: https://github.com/davidemms/OrthoFinder
version: 2.5.5
```

### License

```yaml
data: Use authorized reports only.
redistribution: Review original terms before redistribution.
reference: https://github.com/davidemms/OrthoFinder
weights: unused
```

### Citation

```bibtex
@misc{orthofinder,
  title = {OrthoFinder 2.5.5},
  howpublished = {\url{https://github.com/davidemms/OrthoFinder}}
}
```
