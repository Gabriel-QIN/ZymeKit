# Linclust Ultrafast Clustering

![Linclust Ultrafast Clustering Banner](assets/banner.jpg)

**Linclust Ultrafast Clustering** wraps `MMseqs2 easy-linclust` to perform linear-time $O(N)$ sequence redundancy reduction and representative selection over massive metagenomic protein collections, accepting single FASTA files, sharded multi-FASTA lists, or inline sequence text.

Instead of quadratic all-against-all sequence comparison, Linclust extracts a fixed number of $k$-mers per sequence (`kmer_per_seq`), groups sequences sharing identical $k$-mers around the longest sequence in each group, and verifies cluster membership through gapless and gapped alignment under user-defined sequence identity (`min_seq_id`), coverage mode (`cov_mode`), and aligned fraction (`coverage`) thresholds. After optional `min_cluster_size` filtering, the wrapper summarizes redundancy compression ($R_{\text{comp}}$) and environmental singleton dark-cluster prevalence ($f_{\text{dark}}$):

$$R_{\text{comp}} = \frac{N_{\text{total}}}{\max(1, N_{\text{rep}})}, \qquad f_{\text{dark}} = \frac{N_{\text{singleton}}}{\max(1, N_{\text{rep}})}$$

In metagenomic dark-matter enzyme discovery, Linclust Ultrafast Clustering collapses millions of redundant ORFs from soil, marine, gut, or compost metagenomes into non-redundant cluster representatives before compute-intensive ProstT5 3Di translation, domain segmentation, and 3D structure folding. Quantifying singleton dark clusters alongside dense family clusters helps prioritize rare, divergent GH xylanase and PETase candidates without over-sampling duplicated environmental reads.

**In ZymeKit:** The standalone wrapper merges single or sharded FASTA inputs and executes local `mmseqs easy-linclust` via `MMSEQS_BINARY` or `PATH`, emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`, streamable via `--ndjson`), writes `representatives.fasta`, `clusters.tsv`, `results.json`, and `events.ndjson` when `output_dir` (`--out`) is set, and fails honestly with `BACKEND_UNAVAILABLE` if the `mmseqs` binary is absent.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install binary**: `conda install -c conda-forge -c bioconda mmseqs2` (or place a compiled `mmseqs` binary on `PATH`).
- **Environment variable**: Set `MMSEQS_BINARY` to override the `mmseqs` executable path if it is not on `PATH`. No external model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify linclust_ultrafast
python zymekit.py run linclust_ultrafast --example
python zymekit.py run linclust_ultrafast --file tools/09_metagenomic_dark_matter/sequence_clustering/linclust_ultrafast/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["representative_clusters"], result["compression_ratio"])
```

```bash
cd tools/09_metagenomic_dark_matter/sequence_clustering/linclust_ultrafast
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `fasta_path` | `string \| null` | Conditional | `null` | Path to a single input protein FASTA file (provide exactly one of `fasta_path`, `fasta_paths`, or `sequences`). |
| `fasta_paths` | `array<string> \| null` | Conditional | `null` | Non-empty list of sharded multi-FASTA file paths to merge and cluster jointly. |
| `sequences` | `string \| null` | Conditional | `null` | Inline multi-FASTA protein text. |
| `min_seq_id` | `number` | No | `0.5` | Minimum pairwise sequence identity (`0.1`–`1.0`) passed to `--min-seq-id`. |
| `cov_mode` | `integer` | No | `0` | MMseqs2 alignment coverage mode (`0`–`5`; `0` enforces bidirectional query and target coverage). |
| `coverage` | `number` | No | `0.8` | Minimum aligned sequence fraction (`0.0`–`1.0`) passed to `-c`. |
| `kmer_per_seq` | `integer` | No | `21` | Number of $k$-mers sampled per sequence (`5`–`1000`) passed to `--kmer-per-seq`. |
| `min_cluster_size` | `integer` | No | `1` | Minimum cluster membership required to retain a representative cluster (`>= 1`). |
| `threads` | `integer` | No | `4` | CPU threads passed to MMseqs2 (`1`–`128`). |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `representatives.fasta`, `clusters.tsv`, `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"linclust_ultrafast"`). |
| `backend` | `string` | Clustering backend identifier (`"mmseqs2_easy_linclust"`). |
| `min_seq_id` | `number` | Applied sequence identity threshold. |
| `cov_mode` | `integer` | Applied MMseqs2 coverage mode. |
| `coverage` | `number` | Applied alignment coverage threshold. |
| `kmer_per_seq` | `integer` | Applied $k$-mers per sequence setting. |
| `min_cluster_size` | `integer` | Applied minimum cluster size cutoff. |
| `total_sequences` | `integer` | Total protein sequences ingested across all input shards. |
| `raw_clusters` | `integer` | Total clusters produced by `mmseqs easy-linclust` before size filtering. |
| `representative_clusters` | `integer` | Count of retained representative clusters meeting `min_cluster_size`. |
| `compression_ratio` | `number` | Redundancy reduction factor (`total_sequences / max(1, representative_clusters)`). |
| `dark_singleton_clusters` | `integer` | Count of retained single-member clusters. |
| `dark_cluster_fraction` | `number` | Fraction of retained clusters that are singletons. |
| `representatives` | `array` | Cluster records sorted by descending size (`representative_id`, `cluster_size`, `length_aa`, `is_singleton_dark_cluster`, `members`, `sequence`). |
| `representatives_fasta` | `string` | Non-redundant multi-FASTA string of retained cluster representatives. |
| `clusters_tsv` | `string` | Tab-separated `representative_id<TAB>member_id` membership table for retained clusters. |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **Sensitivity vs. Speed:** Very low identity cutoffs (`min_seq_id < 0.3`) benefit from increasing `kmer_per_seq` (e.g., `80`–`200`) to improve sensitivity at modest memory cost.
- **Execution Timeout:** Each `mmseqs easy-linclust` subprocess runs locally with a 300-second timeout; pre-shard extremely large libraries if needed.
- **Missing Binary:** If `mmseqs` is not on `PATH`, set `MMSEQS_BINARY` or install `mmseqs2` via Conda to resolve `BACKEND_UNAVAILABLE`.

## Sources & Citation

**Source**:
- https://github.com/soedinglab/MMseqs2
- https://doi.org/10.1038/s41467-018-04964-5

**License**: GPL-3.0

**Citation**:
```bibtex
@article{Steinegger2018,
  author = {Steinegger, Martin and S{\"o}ding, Johannes},
  title = {Clustering huge protein sequence sets in linear time},
  journal = {Nature Communications},
  year = {2018},
  volume = {9},
  pages = {2542},
  doi = {10.1038/s41467-018-04964-5}
}
```
