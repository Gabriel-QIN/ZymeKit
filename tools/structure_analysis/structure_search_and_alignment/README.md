# Structure Search & Alignment

Fast 3D structure search, pairwise alignment, and multiple structural alignment.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [Foldseek](foldseek/README.md) | `foldseek` | Local inference | CPU | Foldseek performs ultra-fast 3Di protein structure searches via the Foldseek Web API, fetches RCSB/AFDB hit structures, and runs local pairwise alignments. |
| [DALI](dali/README.md) | `dali` | Local inference | CPU | DALI compares pairs of single-chain PDB protein structures via DaliLite v5 distance-matrix alignment to report Z-score, RMSD, aligned length, and identity. |
| [TM-align](tm_align/README.md) | `tm_align` | Local inference | CPU | TM-align performs sequence-independent pairwise protein structure alignment on PDB or mmCIF inputs to report length-normalized TM-scores and RMSD. |
| [US-align](usalign/README.md) | `usalign` | Local inference | CPU | US-align aligns selected protein or nucleic acid chains from two PDB or mmCIF structures to report length-normalized TM-scores, RMSD, and sequence identity. |
| [TM-Vec](tmvec/README.md) | `tmvec` | Local inference | CPU · GPU | TM-Vec predicts pairwise structural similarity directly from two amino acid sequences using ProtT5-based embeddings and reports cosine similarity and distance. |
| [FoldMason](foldmason/README.md) | `foldmason` | Local inference | CPU | FoldMason aligns two inline PDB or mmCIF protein structures via 3Di structural alphabet progressive alignment and returns the aligned amino acid FASTA. |
