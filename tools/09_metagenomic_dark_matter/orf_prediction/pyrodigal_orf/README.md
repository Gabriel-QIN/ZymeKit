# Pyrodigal ORF Predictor

![Pyrodigal ORF Predictor Banner](assets/banner.jpg)

**Pyrodigal ORF Predictor** identifies complete prokaryotic open reading frames (ORFs) directly from assembled metagenomic DNA contigs using Prodigal's pre-trained metagenomic mode (`meta`), or applies canonical-residue and length quality gating when pre-translated protein FASTAs are supplied.

In nucleotide mode, Pyrodigal evaluates candidate coding frames via dynamic programming over hexamer coding potential, translation initiation motifs (Shine-Dalgarno ribosomal binding sites and alternative start codons), GC-frame bias, and gene-length priors without requiring per-contig training. On top of raw ORF prediction, this workflow enforces a strict `partial=00` boundary completeness gate alongside translated protein length bounds so 5'- and 3'-truncated contig-edge fragments are separated cleanly from full-length coding sequences:

$$S(\text{ORF}) = S_{\text{coding}} + S_{\text{start}} + S_{\text{RBS}} + S_{\text{length}}, \qquad \mathrm{complete}(\text{ORF}) \iff (\text{partial}_5 = 0) \land (\text{partial}_3 = 0) \land (L_{\min} \le L_{\text{aa}} \le L_{\max})$$

In metagenomic dark-matter enzyme discovery, Pyrodigal ORF Predictor acts as the entry-stage gene caller for environmental assemblies, metagenome-assembled genomes (MAGs), and short de novo contigs targeting glycoside hydrolase (GH) xylanases, PETase-like polyesterases, and uncharacterized biosynthetic operons. Rejecting edge-truncated fragments and ambiguous or internal-stop protein records prevents broken pseudogenes from masquerading as novel structural folds or failing catalytic triad auditing downstream.

**In ZymeKit:** The standalone wrapper runs local `pyrodigal.GeneFinder(meta=True)` inference on inline or file-based DNA contigs (or local canonical-residue/length gating on protein FASTAs), emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, streamable via `--ndjson`), writes `complete_orfs.fasta`, `results.json`, and `events.ndjson` when `output_dir` (`--out`) is provided, and fails honestly with `BACKEND_UNAVAILABLE` if the `pyrodigal` Python package is missing during nucleotide execution.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install dependencies**: `bash install.sh` or `pip install -r requirements.txt` (`pyrodigal>=3.0`).
- **Model weights**: Pre-trained Prodigal metagenomic clade profiles are bundled inside the `pyrodigal` wheel; no external weight download or environment variable is required.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify pyrodigal_orf
python zymekit.py run pyrodigal_orf --example
python zymekit.py run pyrodigal_orf --file tools/09_metagenomic_dark_matter/orf_prediction/pyrodigal_orf/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["complete_orf_count"], result["rejected_count"])
```

```bash
cd tools/09_metagenomic_dark_matter/orf_prediction/pyrodigal_orf
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string \| null` | Conditional | `null` | Inline DNA contig(s) or protein FASTA text (mutually exclusive with `fasta_path`). |
| `fasta_path` | `string \| null` | Conditional | `null` | Path to a DNA contig or protein FASTA file (mutually exclusive with `sequence`). |
| `input_type` | `string` | No | `"auto"` | Input modality: `"auto"` (infers nucleotide when IUPAC nucleotide content exceeds 85%), `"nucleotide"`, or `"protein"`. |
| `require_complete` | `boolean` | No | `true` | Reject 5'- or 3'-truncated ORFs running off contig boundaries (`partial != "00"`). |
| `min_length_aa` | `integer` | No | `80` | Minimum translated protein length in amino acids (`10`–`5000`); also sets Pyrodigal `min_gene = max(30, min_length_aa * 3)`. |
| `max_length_aa` | `integer` | No | `2000` | Maximum translated protein length in amino acids (`10`–`10000`, must be `>= min_length_aa`). |
| `translation_table` | `integer` | No | `11` | NCBI genetic code table (`1`–`25`) applied to nucleotide ORF translation (`11` = Bacterial/Archaeal). |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `complete_orfs.fasta`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"pyrodigal_orf"`). |
| `input_type_detected` | `string` | Resolved input modality (`"nucleotide"` or `"protein"`). |
| `require_complete` | `boolean` | Whether the `partial=00` boundary completeness gate was enforced. |
| `num_input_records` | `integer` | Total FASTA records parsed from the input. |
| `raw_orf_count` | `integer` | Total raw ORFs predicted (or input protein records evaluated) prior to filtering. |
| `complete_orf_count` | `integer` | Number of ORFs retained after completeness, residue, and length gating. |
| `rejected_count` | `integer` | Number of ORFs or proteins rejected by gating filters. |
| `complete_orfs` | `array` | Retained ORF records (`orf_id`, `contig_id`, `partial_code`, `complete`, `length_aa`, `protein_sequence`; plus `start`, `end`, `strand`, `score` for nucleotide calls). |
| `rejected_orfs` | `array` | Rejected records with `orf_id`, `reason` (`partial_edge_truncated`, `length_out_of_bounds`, `invalid_amino_acids`, or `internal_stop_or_ambiguous`), and `length_aa`. |
| `complete_orfs_fasta` | `string` | Multi-FASTA text of retained complete protein sequences. |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **Prokaryotic Architecture:** Metagenomic Prodigal models assume intronless prokaryotic/phage coding frames and do not predict eukaryotic splice junctions.
- **Ambiguous Residues:** In `protein` mode, sequences containing internal stop codons (`*`) or ambiguous residues (`B`, `Z`, `X`, `U`, `O`) are rejected into `rejected_orfs`.
- **Missing Backend:** Nucleotide mode requires the `pyrodigal` package; install via `bash install.sh` to resolve `BACKEND_UNAVAILABLE`.

## Sources & Citation

**Source**:
- https://github.com/althonos/pyrodigal
- https://doi.org/10.21105/joss.04296

**License**: GPL-3.0

**Citation**:
```bibtex
@article{Larralde2022,
  author = {Larralde, Martin},
  title = {Pyrodigal: Python bindings and interface to Prodigal, an efficient method for gene prediction in prokaryotes},
  journal = {Journal of Open Source Software},
  year = {2022},
  volume = {7},
  number = {72},
  pages = {4296},
  doi = {10.21105/joss.04296}
}
```
