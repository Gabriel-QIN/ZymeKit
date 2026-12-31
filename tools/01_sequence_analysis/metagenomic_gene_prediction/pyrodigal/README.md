# Pyrodigal

![Pyrodigal Banner](assets/banner.jpg)

**Pyrodigal** is a high-performance Cython binding to the Prodigal prokaryotic gene-finding algorithm for rapid open reading frame (ORF) prediction, start-site refinement, and completeness assessment directly from assembled genomes and metagenomic contigs.

Pyrodigal evaluates candidate coding frames using dynamic programming across hexamer coding potential, translation initiation signals (Shine-Dalgarno ribosomal binding motifs and alternative starts), GC-frame bias, and gene-length priors. In metagenomic mode (`meta=True`), it applies pre-trained Prodigal clade profiles across short contigs without requiring a minimum training sequence length, while computing per-ORF GC percentage and 5'/3' edge-completeness flags:

$$S(\text{ORF}) = S_{\text{coding}} + S_{\text{start}} + S_{\text{RBS}} + S_{\text{length}}$$

In enzyme discovery and metagenomic mining, Pyrodigal extracts full-length and partial catalytic coding sequences from environmental assemblies, de novo contigs, and MAGs prior to homology search, family classification, and structure prediction. Tracking `partial_5` and `partial_3` truncation flags prevents incomplete fragments from contaminating downstream kinetic or stability screens.

**In ZymeKit:** The standalone wrapper runs local `pyrodigal.GeneFinder` inference on either an inline DNA/FASTA `sequence` or a nucleotide `fasta_path` with configurable `meta`, `closed`, `mask`, `min_gene`, and `translation_table` options, returning per-contig ORF coordinates, completeness flags (`partial_5`, `partial_3`, `complete`), GC%, RBS motif, score, and translated `protein_sequence`.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install dependencies**: `bash install.sh` or `pip install -r requirements.txt` (`pyrodigal>=3.0.0`).
- **Pre-trained metagenomic profiles**: Bundled directly inside the `pyrodigal` Python wheel; no external weight download is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify pyrodigal
python zymekit.py run pyrodigal --example
python zymekit.py run pyrodigal --file tools/sequence_analysis/metagenomic_gene_prediction/pyrodigal/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/metagenomic_gene_prediction/pyrodigal
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string \| null` | Conditional | `null` | Inline DNA contig sequence or multi-record FASTA text (mutually exclusive with `fasta_path`). |
| `fasta_path` | `string \| null` | Conditional | `null` | Path to a nucleotide FASTA file (mutually exclusive with `sequence`). |
| `meta` | `boolean` | No | `true` | Use metagenomic pre-trained models; set `false` for single-genome training on long assemblies. |
| `closed` | `boolean` | No | `false` | Disallow ORFs running off contig boundaries (`partial_5` / `partial_3` truncation). |
| `mask` | `boolean` | No | `false` | Prevent predicted genes from crossing stretches of ambiguous `N` bases. |
| `min_gene` | `integer` | No | `90` | Minimum nucleotide length (30–3000 bp) for a complete predicted ORF. |
| `translation_table` | `integer` | No | `11` | NCBI genetic code table used to translate predicted ORFs (11 = Bacterial/Archaeal). |

| Output Field | Type | Description |
|---|---|---|
| `backend_version` | `string` | Installed Pyrodigal library version. |
| `mode` | `string` | Gene-finding mode used (`meta` or `single`). |
| `translation_table` | `integer` | NCBI translation table applied during protein translation. |
| `num_contigs` | `integer` | Total number of input DNA contigs processed. |
| `total_bp` | `integer` | Total nucleotide base pairs across all input contigs. |
| `num_genes` | `integer` | Total number of predicted ORFs. |
| `complete_genes` | `integer` | Number of predicted ORFs intact at both 5' and 3' boundaries. |
| `partial_genes` | `integer` | Number of predicted ORFs truncated at one or both contig edges. |
| `genes` | `array` | List of ORF objects (`contig_id`, `gene_index`, `start`, `end`, `strand`, `length_nt`, `length_aa`, `partial_5`, `partial_3`, `complete`, `gc_percent`, `start_type`, `rbs_motif`, `score`, `protein_sequence`). |

## Limitations & Troubleshooting

- Single-genome training (`meta=false`) requires at least ~20 kb of input sequence; shorter contigs fail training and should use `meta=true`.
- Designed for prokaryotic and phage coding architectures (intronless ORFs); eukaryotic spliced genes are not modeled.
- Input must contain valid IUPAC nucleotide characters (`A`, `C`, `G`, `T`, `U`, `R`, `Y`, `S`, `W`, `K`, `M`, `B`, `D`, `H`, `V`, `N`).

## Sources & Citation

**Source**:
- https://github.com/althonos/pyrodigal
- https://doi.org/10.21105/joss.04296

**License**: GPL-3.0-or-later

**Citation**:
```bibtex
@article{Larralde2022,
  doi = {10.21105/joss.04296},
  url = {https://doi.org/10.21105/joss.04296},
  year = {2022},
  publisher = {The Open Journal},
  volume = {7},
  number = {72},
  pages = {4296},
  author = {Martin Larralde},
  title = {Pyrodigal: Python bindings and interface to Prodigal, an efficient method for gene prediction in prokaryotes},
  journal = {Journal of Open Source Software}
}
```
