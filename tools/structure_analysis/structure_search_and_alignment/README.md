# Structure Search And Alignment

Part of **[Structure Analysis](../README.md)**.

Protein 3D fold is often conserved long after sequence similarity fades below detection limits. **Structure search and alignment** compares backbones using metrics like TM-score and RMSD to discover remote structural homologs and superimpose active sites.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [dali](dali/README.md) | `dali` | Compare a single chain from each of two PDB inputs. |
| [foldmason](foldmason/README.md) | `foldmason` | Align two inline PDB or mmCIF structures and return amino acid FASTA. |
| [foldseek](foldseek/README.md) | `foldseek` | Search protein structures via Foldseek Web API (default), download hit PDB/mmCIF files in parallel from RCSB/AlphaFol... |
| [protrek_structure_search](protrek_structure_search/README.md) | `protrek_structure_search` | — |
| [tm_align](tm_align/README.md) | `tm_align` | Compare the first protein segment of two PDB or mmCIF records with TM-align. Return ordered length-normalized TM-scor... |
| [tmvec](tmvec/README.md) | `tmvec` | Compute TM-Vec cosine similarity and distance between two existing records. No database search. |
| [usalign](usalign/README.md) | `usalign` | Compare one selected chain from each of two supplied PDB or mmCIF records with US-align. Return TM-scores, model leng... |
