# Sequence Alignment

Part of **[Sequence Analysis](../README.md)**.

Sequence alignment compares two or more amino-acid sequences to identify homologous regions, conserved catalytic motifs, and evolutionary insertions or deletions. **Multiple sequence alignment (MSA)** is a foundational step for phylogenetic inference, conservation scoring, family profile building, and structure prediction.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [clustalo](clustalo/README.md) | `clustalo` | Compute an ordered protein alignment with Clustal Omega and optional iterative refinement. |
| [dali_masked_msa](dali_masked_msa/README.md) | `dali_masked_msa` | Perform conservation and occupancy-based MSA masking and filtering, returning column occupancy, Shannon entropy, cons... |
| [mafft](mafft/README.md) | `mafft` | Align short protein sequences with MAFFT 7 and return gapped rows in input order. |
| [muscle](muscle/README.md) | `muscle` | Align short protein records with MUSCLE 5 and restore input order after a single replicate. |
