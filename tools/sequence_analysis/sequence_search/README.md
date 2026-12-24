# Sequence Search

Part of **[Sequence Analysis](../README.md)**.

Sequence search retrieves evolutionarily related homologs from large protein databases using pairwise similarity or profile Hidden Markov Models (HMMs). **Homology search** is the primary entry point for discovering new enzyme candidates and assigning putative functions from known sequences.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [blastp](blastp/README.md) | `blastp` | Pairwise BLASTp on two supplied strings, no external database. |
| [hmmbuild](hmmbuild/README.md) | `hmmbuild` | Build a profile HMM from a protein multiple sequence alignment (FASTA, A3M, or Stockholm) using HMMER 3 hmmbuild and ... |
| [hmmsearch](hmmsearch/README.md) | `hmmsearch` | Score supplied targets against a temporary profile built from an existing alignment. |
| [mmseqs](mmseqs/README.md) | `mmseqs` | Search an inline protein FASTA collection with one supplied protein query. |
| [phmmer](phmmer/README.md) | `phmmer` | Search query protein FASTA sequence(s) against a multi-record target FASTA database using HMMER 3 phmmer and return r... |
| [protrek_sequence_search](protrek_sequence_search/README.md) | `protrek_sequence_search` | — |
