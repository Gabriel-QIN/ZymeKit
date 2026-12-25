# Structure Search & Alignment

Fast 3D structure search, pairwise alignment, and multiple structural alignment.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [Foldseek](foldseek/README.md) | `foldseek` | Local inference | CPU | Search protein structures via Foldseek Web API (default), download hit PDB/mmCIF files in parallel from RCSB/AlphaFold DB, or run local pairwise Foldseek easy-search. |
| [DALI](dali/README.md) | `dali` | Local inference | CPU | Compare a single chain from each of two PDB inputs. |
| [TM-align](tm_align/README.md) | `tm_align` | Local inference | CPU | Compare the first protein segment of two PDB or mmCIF records with TM-align. Return ordered length-normalized TM-scores, aligned length and RMSD. |
| [US-align](usalign/README.md) | `usalign` | Local inference | CPU | Compare one selected chain from each of two supplied PDB or mmCIF records with US-align. Return TM-scores, model lengths, fitted RMSD and identity. |
| [TM-Vec](tmvec/README.md) | `tmvec` | Local inference | CPU · GPU | Compute TM-Vec cosine similarity and distance between two existing records. No database search. |
| [FoldMason](foldmason/README.md) | `foldmason` | Local inference | CPU | Align two inline PDB or mmCIF structures and return amino acid FASTA. |
