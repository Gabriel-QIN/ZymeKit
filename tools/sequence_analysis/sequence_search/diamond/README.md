# DIAMOND

![DIAMOND Banner](assets/banner.jpg)

**DIAMOND** is a high-throughput sequence aligner for protein and translated DNA searches that achieves BLAST-level sensitivity at orders-of-magnitude greater speed using double-indexed spaced seeds and banded Smith-Waterman alignment.

DIAMOND builds a compressed, double-indexed representation of both query and target protein sequences using spaced seed shapes over reduced amino-acid alphabets, rapidly pruning unrelated sequence pairs before performing exact Smith-Waterman extension and computing expectation values ($E$-values) and bit scores. Multiple sensitivity modes—from `fast` through `ultra-sensitive`—trade alignment speed for remote-homolog recall down to low pairwise sequence identities:

$$E = K \, m \, n \, e^{-\lambda S}$$

In enzyme discovery and functional annotation, DIAMOND enables rapid homology screening of metagenomic ORF libraries against curated enzyme family databases, clustering candidate sequences into orthologous groups, and ranking homologs prior to structural modeling and active-site analysis.

**In ZymeKit:** The standalone wrapper runs `diamond makedb` followed by `diamond blastp` on inline protein `query` and `targets` sequences (or `query_fasta_path` / `target_fasta_path`), with configurable `evalue`, `sensitivity` (`fast`, `mid-sensitive`, `sensitive`, `more-sensitive`, `very-sensitive`, `ultra-sensitive`), `max_target_seqs`, and `threads`, returning tabular HSP hits (`query_id`, `target_id`, `pident`, `length`, `evalue`, `bitscore`).

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install binary**: `bash install.sh` or `conda install -c bioconda diamond`
- **Environment variable**: Ensure `diamond` is on `PATH` or set `DIAMOND_BIN` to the `diamond` executable path. No external model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify diamond
python zymekit.py run diamond --example
python zymekit.py run diamond --file tools/sequence_analysis/sequence_search/diamond/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_search/diamond
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `query` | `string \| null` | Conditional | `null` | Inline query protein sequence or multi-record FASTA text (mutually exclusive with `query_fasta_path`). |
| `query_fasta_path` | `string \| null` | Conditional | `null` | Path to query protein FASTA file (mutually exclusive with `query`). |
| `targets` | `string \| null` | Conditional | `null` | Inline target protein FASTA text or single sequence (mutually exclusive with `target_fasta_path`). |
| `target_fasta_path` | `string \| null` | Conditional | `null` | Path to target protein FASTA file (mutually exclusive with `targets`). |
| `evalue` | `number` | No | `0.001` | Maximum expectation value (`1e-100` to `1000`) to report alignments. |
| `sensitivity` | `string` | No | `sensitive` | Sensitivity preset: `fast`, `mid-sensitive`, `sensitive`, `more-sensitive`, `very-sensitive`, or `ultra-sensitive`. |
| `max_target_seqs` | `integer` | No | `25` | Maximum target sequences reported per query (`1` to `10000`). |
| `threads` | `integer` | No | `1` | CPU threads passed to DIAMOND (`1` to `64`). |

| Output Field | Type | Description |
|---|---|---|
| `backend_version` | `string` | Installed DIAMOND binary version string. |
| `sensitivity` | `string` | Sensitivity mode used for the alignment run. |
| `evalue_cutoff` | `number` | E-value cutoff applied during `diamond blastp`. |
| `max_target_seqs` | `integer` | Maximum target sequence cap per query. |
| `num_queries` | `integer` | Number of query protein records aligned. |
| `num_targets` | `integer` | Number of target protein records indexed. |
| `num_hits` | `integer` | Total tabular HSP alignments returned. |
| `hits` | `array` | List of hit objects (`query_id`, `target_id`, `pident`, `length`, `evalue`, `bitscore`). |

## Limitations & Troubleshooting

- Protein sequences only (`blastp` workflow); nucleotide queries require prior ORF prediction (e.g., via `pyrodigal`).
- Builds a temporary `.dmnd` database per invocation; for multi-million-sequence databases, supply a pre-filtered target FASTA.
- If `diamond` is not on `PATH`, set `DIAMOND_BIN` or configure `local.json["diamond"]["bin"]`.

## Sources & Citation

**Source**:
- https://github.com/bbuchfink/diamond
- https://doi.org/10.1038/s41592-021-01101-x

**License**: GPL-3.0-or-later

**Citation**:
```bibtex
@article{Buchfink2021,
  author = {Buchfink, Benjamin and Reuter, Klaus and Drost, Hajk-Georg},
  title = {Sensitive protein alignments at tree-of-life scale using DIAMOND},
  journal = {Nature Methods},
  year = {2021},
  volume = {18},
  number = {4},
  pages = {366--368},
  doi = {10.1038/s41592-021-01101-x}
}
```
