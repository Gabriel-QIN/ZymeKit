# OrthoFinder

![OrthoFinder Banner](assets/banner.jpg)

**OrthoFinder** is a comparative genomics platform for phylogenetic orthology inference across multiple proteomes. It resolves cross-species orthogroups, pairwise orthologs, gene trees, species trees, and gene duplication events while correcting for gene-length bias and paralogy pitfalls that limit reciprocal best-hit methods.

Given protein FASTA files for a set of species, OrthoFinder performs all-versus-all sequence searches (for example with DIAMOND), normalizes similarity scores for sequence length, and clusters genes into orthogroups with MCL. In full phylogenetic runs, it also infers rooted gene trees for each orthogroup, reconstructs the species tree, and reconciles gene and species histories to separate orthologs from paralogs.

In enzyme discovery and engineering, OrthoFinder tracks enzyme family expansions, lineage-specific gene duplications, and conserved single-copy orthologs across organisms, helping distinguish true functional orthologs from neofunctionalized paralogs.

**In ZymeKit:** This wrapper supports two operations: `infer_orthogroups` (default), which runs the local `orthofinder` binary (`-S diamond -og`) on 2 to 20 species protein FASTA proteomes to infer orthogroups and return member lists and gene-count summaries, and `inspect_report`, which validates and summarizes an existing `Orthogroups.GeneCount.tsv` table without executing inference.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run orthofinder --example
python zymekit.py run orthofinder --file tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/orthofinder
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/davidemms/OrthoFinder
- https://doi.org/10.1186/s13059-019-1832-y

**Citation**:
```bibtex
@article{emms2019orthofinder,
  title = {{OrthoFinder}: phylogenetic orthology inference for comparative genomics},
  author = {Emms, David M. and Kelly, Steven},
  journal = {Genome Biology},
  year = {2019},
  volume = {20},
  pages = {238},
  doi = {10.1186/s13059-019-1832-y}
}
```
