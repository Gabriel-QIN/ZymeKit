# Sequence Clustering

Part of **[Sequence Analysis](../README.md)**.

Large sequence collections from metagenomes and databases contain extensive redundancy. **Sequence clustering and filtering** group similar sequences by identity thresholds, deduplicate datasets, summarize length/composition statistics, and prepare clean non-redundant candidate sets for downstream modeling.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [cdhit](cdhit/README.md) | `cdhit` | Cluster supplied rows with CD-HIT. Only equal-length records can share a cluster. |
| [codon_optimize_gene](codon_optimize_gene/README.md) | `codon_optimize_gene` | Deterministically codon-optimize a protein sequence for E. coli, yeast, or human expression with restriction-site avo... |
| [fasta_summary](fasta_summary/README.md) | `fasta_summary` | Summarize a supplied unaligned ASCII FASTA document in memory. |
| [fastatojson](fastatojson/README.md) | `fastatojson` | Read ordinary FASTA text as JSON-compatible records without generating jobs. |
| [identity_filter](identity_filter/README.md) | `identity_filter` | — |
| [novelty_filter](novelty_filter/README.md) | `novelty_filter` | — |
| [sequence_deduplicate](sequence_deduplicate/README.md) | `sequence_deduplicate` | Group exact text duplicates after case and whitespace normalization. |
| [sequence_eligibility](sequence_eligibility/README.md) | `sequence_eligibility` | Evaluate protein sequences for length, canonical amino-acid alphabet, and model-specific caps (ESM-1b/CLEAN 1022, HIT... |
