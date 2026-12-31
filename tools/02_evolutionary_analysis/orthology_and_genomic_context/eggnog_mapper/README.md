# eggNOG-mapper

![eggNOG-mapper Banner](assets/banner.jpg)

**eggNOG-mapper** is a high-throughput functional annotation tool that assigns functions to novel proteins and metagenomic open reading frames using precomputed orthology relationships from the eggNOG database. By restricting annotation transfer to fine-grained orthologs rather than raw top sequence hits, it reduces false functional transfers from diverged paralogs.

In the full eggNOG-mapper workflow, query sequences are aligned against the eggNOG database using DIAMOND, MMseqs2, or HMMER to identify seed orthologs and phylogenetic orthologous groups. Curated functional descriptors — including Gene Ontology (GO) terms, KEGG pathways, COG/KOG categories, EC numbers, Pfam domains, and CAZy families — are then propagated to each query in a structured `.emapper.annotations` table.

In enzyme discovery and engineering, eggNOG-mapper rapidly annotates large genome and metagenome batches with EC numbers, domain architectures, and pathway context, accelerating candidate triaging for biosynthetic and biocatalytic screening.

**In ZymeKit:** This wrapper is a report reader only (`operation="inspect_report"`, `inference_executed=False`) that parses an existing tab-separated `.emapper.annotations` file validated against the installed eggNOG-mapper 2.1 header and counts populated versus missing values for `Description`, `GOs`, `EC`, `Preferred_name`, or `PFAMs`. It does not execute sequence searches or functional annotation against `eggnog.db`.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run eggnog_mapper --example
python zymekit.py run eggnog_mapper --file tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/eggnog_mapper
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

The local eggnog.db database is absent. This reader does not execute annotation or search. Field presence alone does not verify correctness. Example rows are illustrative parser inputs. No original inference is claimed.

Restore the original 2.1 header if a spreadsheet reordered columns.

## Sources & Citation

**Source**:
- https://github.com/eggnogdb/eggnog-mapper
- https://doi.org/10.1093/molbev/msab293

**Citation**:
```bibtex
@article{cantalapiedra2021eggnog,
  title = {{eggNOG-mapper} v2: Functional Annotation, Orthology Assignments, and Domain Prediction at the Metagenomic Scale},
  author = {Cantalapiedra, Carlos P. and Hern{\'a}ndez-Plaza, Ana and Letunic, Ivica and Bork, Peer and Huerta-Cepas, Jaime},
  journal = {Molecular Biology and Evolution},
  year = {2021},
  volume = {38},
  number = {12},
  pages = {5825--5829},
  doi = {10.1093/molbev/msab293}
}
```
