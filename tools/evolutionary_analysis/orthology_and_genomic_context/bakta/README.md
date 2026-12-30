# Bakta

**Bakta** is a rapid and standardized annotation pipeline for bacterial genomes, metagenome-assembled genomes (MAGs), plasmids, and enzyme-encoding contigs. It identifies coding sequences (CDS), tRNAs, tmRNAs, rRNAs, ncRNAs, CRISPR arrays, pseudogenes, and origins of replication, and produces publication-ready GFF3, GenBank (GBFF), TSV, and protein FASTA (FAA) outputs.

**In ZymeKit:** This standalone wrapper runs `bakta` against the local Bakta database (`db-light` by default) on an inline FASTA string (`genome_fasta`) or file (`genome_path`), returning parsed feature annotations, summary counts, and the full `.gff3`, `.gbff`, `.tsv`, and `.faa` text outputs.

## Installation & Database

```bash
# Check an existing Bakta environment and database
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check

# Install into a dedicated Conda environment and download the light database
TOOL_PREFIX=/path/to/environments/bakta \
BAKTA_DB=/path/to/databases/bakta_light \
bash install.sh
```

**Environment variables**:

- `BAKTA_BINARY`: optional explicit path to the `bakta` executable.
- `BAKTA_DB`: path to the Bakta database directory containing `bakta.db` (defaults to `data/db-light` or `data/`).
- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.
- `PYTHON_BIN`: Python interpreter used by `install.sh --check`.

## Quickstart

```bash
cd tools/evolutionary_analysis/orthology_and_genomic_context/bakta
python api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["num_cds"], result["features"][0]["product"])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `genome_fasta` | `string \| null` | No | `null` | Inline nucleotide FASTA text (mutually exclusive with `genome_path`). |
| `genome_path` | `string \| null` | No | `null` | Path to a nucleotide FASTA file. |
| `db_path` | `string \| null` | No | `null` | Optional override for the Bakta database directory. |
| `genus` | `string \| null` | No | `null` | Optional genus metadata. |
| `species` | `string \| null` | No | `null` | Optional species metadata. |
| `strain` | `string \| null` | No | `null` | Optional strain metadata. |
| `locus_tag` | `string \| null` | No | `null` | Optional locus tag prefix. |
| `translation_table` | `integer` | No | `11` | NCBI bacterial genetic code (`11`, `4`, or `25`). |
| `meta` | `boolean` | No | `false` | Run CDS prediction in metagenome mode (`--meta`). |
| `complete` | `boolean` | No | `false` | Mark input sequences as complete replicons. |
| `min_contig_length` | `integer` | No | `1` | Minimum contig length retained for annotation. |
| `skip_plot` | `boolean` | No | `true` | Skip circular genome plot generation. |
| `skip_crispr` | `boolean` | No | `false` | Skip CRISPR array detection. |
| `threads` | `integer` | No | `4` | CPU threads passed to Bakta. |
| `timeout` | `integer` | No | `600` | Subprocess timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `backend` | `string` | Always `"bakta"`. |
| `backend_version` | `string` | Installed Bakta version string. |
| `db_path` | `string` | Resolved Bakta database path used. |
| `num_contigs` | `integer` | Number of input FASTA records. |
| `num_features` | `integer` | Total annotated features parsed from TSV. |
| `num_cds` | `integer` | Number of CDS features annotated. |
| `summary` | `object` | Parsed key-value metrics from Bakta `.txt` summary. |
| `features` | `array` | Parsed TSV feature table rows. |
| `gff3` | `string` | Full GFF3 output text. |
| `gbff` | `string` | Full GenBank flatfile output text. |
| `tsv` | `string` | Full TSV annotation table. |
| `faa` | `string` | Predicted protein FASTA output. |

## Sources & Citation

- Source: https://github.com/oschwengers/bakta
- Light database: Zenodo DOI `10.5281/zenodo.14916843`
- License: GPL-3.0
- Schwengers, O. et al. Bakta: rapid and standardized annotation of bacterial genomes via alignment-free sequence identification. *Microbial Genomics* 7(11), 000685 (2021). https://doi.org/10.1099/mgen.0.000685
