# Sequence Search

Homology search against protein sequence databases and profile HMMs.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [BLASTp](blastp/README.md) | `blastp` | Local inference | CPU | Pairwise BLASTp on two supplied strings, no external database. |
| [MMseqs2](mmseqs/README.md) | `mmseqs` | Local inference | CPU | Search an inline protein FASTA collection with one supplied protein query. |
| [HMMER](hmmsearch/README.md) | `hmmsearch` | Local inference | CPU | Score supplied targets against a temporary profile built from an existing alignment. |
| [DIAMOND](diamond/README.md) | `diamond` | Local inference | CPU | Fast protein homology alignment using DIAMOND (makedb + blastp) on inline sequences or FASTA files. |
