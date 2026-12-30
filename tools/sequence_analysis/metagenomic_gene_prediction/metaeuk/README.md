# MetaEuk

![MetaEuk Banner](assets/banner.jpg)

**MetaEuk** is a reference-based gene discovery and exon-intron structure prediction toolkit for eukaryotic metagenomic contigs and genomes. Built on the fast MMseqs2 homology search engine, it translates contigs in six reading frames, matches them against protein reference databases, chains compatible exons using dynamic programming, and outputs spliced protein sequences, coding nucleotide sequences, and GFF3 annotations.

**In ZymeKit:** This standalone wrapper executes `metaeuk easy-predict` on nucleotide contigs (`contigs_path` or `contigs_fasta`) and reference proteins (`targets_path` or `targets_fasta`), returning structured exon/intron coordinates, E-values, alignment scores, translated protein sequences, coding sequences, and GFF3 text.

## Installation

```bash
# Check an existing MetaEuk environment
PYTHON_BIN=/path/to/env/bin/python bash install.sh --check

# Install into a dedicated Conda environment
TOOL_PREFIX=/path/to/environments/metaeuk bash install.sh
```

**Environment variables**:

- `METAEUK_BINARY`: optional explicit path to the `metaeuk` executable, overriding `PATH` lookup.
- `TOOL_PREFIX`: target Conda prefix for `bash install.sh`.
- `PYTHON_BIN`: Python interpreter used by `install.sh --check`.

## Quickstart

```bash
cd tools/sequence_analysis/metagenomic_gene_prediction/metaeuk
python api.py < examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["num_predictions"], result["predictions"][0]["num_exons"])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `contigs_fasta` | `string \| null` | No | `null` | Inline nucleotide contig FASTA text (mutually exclusive with `contigs_path`). |
| `contigs_path` | `string \| null` | No | `null` | Path to a nucleotide contig FASTA file. |
| `targets_fasta` | `string \| null` | No | `null` | Inline reference protein FASTA text (mutually exclusive with `targets_path`). |
| `targets_path` | `string \| null` | No | `null` | Path to a reference protein FASTA file. |
| `sensitivity` | `number` | No | `4.0` | MMseqs2 search sensitivity (`1.0` faster to `7.5` sensitive). |
| `evalue` | `number` | No | `0.001` | Maximum combined E-value (`--metaeuk-eval`). |
| `target_cov` | `number` | No | `0.5` | Minimum target protein coverage fraction (`--metaeuk-tcov`). |
| `min_length` | `integer` | No | `15` | Minimum codon count per ORF. |
| `max_intron` | `integer` | No | `10000` | Maximum allowed intron length in nt. |
| `min_intron` | `integer` | No | `15` | Minimum allowed intron length in nt. |
| `translation_table` | `integer` | No | `1` | NCBI genetic code table (`1` = canonical eukaryotic). |
| `allow_overlap` | `boolean` | No | `false` | Allow overlapping same-strand predictions. |
| `threads` | `integer` | No | `4` | CPU threads passed to MetaEuk. |
| `timeout` | `integer` | No | `300` | Subprocess timeout in seconds. |

| Output Field | Type | Description |
|---|---|---|
| `backend` | `string` | Always `"metaeuk"`. |
| `backend_version` | `string` | Installed MetaEuk version string. |
| `num_contigs` | `integer` | Number of input nucleotide contigs. |
| `num_targets` | `integer` | Number of input reference proteins. |
| `num_predictions` | `integer` | Number of predicted spliced genes. |
| `predictions` | `array` | Per-gene target/contig IDs, strand, score, E-value, exons, protein and codon sequences. |
| `gff` | `string` | Raw GFF3 annotation output from MetaEuk. |

## Limitations

- **Reference-based**: MetaEuk requires a protein reference FASTA (`targets_fasta` / `targets_path`); for *de novo* prokaryotic ORF prediction without references, use `pyrodigal`.
- **CPU execution**: Runs on CPU with OpenMP threads (`threads`).

## Sources & Citation

- Source: https://github.com/soedinglab/metaeuk
- License: GPL-3.0
- Levy Karin, E., Mirdita, M. & Söding, J. MetaEuk—sensitive, high-throughput gene discovery, and annotation for large-scale eukaryotic metagenomics. *Microbiome* 8, 48 (2020). https://doi.org/10.1186/s40168-020-00808-x
