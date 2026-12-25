# Sequence Search

Homology search against protein sequence databases and profile HMMs.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [BLASTp](blastp/README.md) | `blastp` | Local inference | CPU | BLASTp performs local pairwise protein sequence alignment to report HSP identity, length, E-value, and bit score. |
| [MMseqs2](mmseqs/README.md) | `mmseqs` | Local inference | CPU | MMseqs2 searches a query protein against an inline target collection using fast k-mer prefiltering and local alignment. |
| [HMMER](hmmsearch/README.md) | `hmmsearch` | Local inference | CPU | HMMER builds a temporary profile HMM from an aligned protein set and scores target sequences for remote homology. |
