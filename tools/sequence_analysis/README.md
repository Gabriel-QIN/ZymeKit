# Sequence Analysis

Search, alignment, clustering, and protein language models. Contains **12 tools** across **4 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Protein Representation](protein_representation/README.md) | 5 | Pretrained protein language models for sequence, structure, and trimodal embeddings. |
| [Sequence Alignment](sequence_alignment/README.md) | 3 | Multiple sequence alignment algorithms for protein families. |
| [Sequence Clustering](sequence_clustering/README.md) | 1 | Fast sequence redundancy reduction and homology clustering. |
| [Sequence Search](sequence_search/README.md) | 3 | Homology search against protein sequence databases and profile HMMs. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [ESM-2](protein_representation/esm2/README.md) | `esm2` | Local inference | Protein Representation | ESM-2 computes pooled protein language model embeddings and pairwise cosine or Euclidean similarity from amino acid sequences. |
| [ProtT5](protein_representation/prott5/README.md) | `prott5` | Local inference | Protein Representation | ProtT5 computes 1,024-dimensional mean-pooled T5 encoder embeddings and pairwise sequence similarity with rare-residue normalization. |
| [SaProt](protein_representation/saprot/README.md) | `saprot` | Local inference | Protein Representation | SaProt encodes paired amino acid and Foldseek 3Di structural tokens into structure-aware protein embeddings and pairwise similarity. |
| [ProTrek](protein_representation/protrek/README.md) | `protrek` | Local inference | Protein Representation | ProTrek computes 1,024-dimensional contrastive sequence embeddings and temperature-scaled pairwise similarity using its sequence encoder. |
| [ESM3](protein_representation/esm3/README.md) | `esm3` | Local inference | Protein Representation | ESM3 provides local sequence-track tokenization and comparison via MCP, with pooled Open Small embeddings available in Python when weights are installed. |
| [MAFFT](sequence_alignment/mafft/README.md) | `mafft` | Local inference | Sequence Alignment | MAFFT computes fast, accurate multiple sequence alignments of protein sequences using FFT-based homology detection and iterative refinement. |
| [MUSCLE](sequence_alignment/muscle/README.md) | `muscle` | Local inference | Sequence Alignment | MUSCLE 5 aligns protein sequences using its standard or Super5 algorithm with optional guide-tree permutation and parameter perturbation. |
| [Clustal Omega](sequence_alignment/clustalo/README.md) | `clustalo` | Local inference | Sequence Alignment | Clustal Omega produces scalable protein multiple sequence alignments using mBed guide trees and HMM profile-profile alignment. |
| [CD-HIT](sequence_clustering/cdhit/README.md) | `cdhit` | Local inference | Sequence Clustering | CD-HIT clusters equal-length protein sequences by sequence identity using a greedy short-word filter and returns index groups. |
| [BLASTp](sequence_search/blastp/README.md) | `blastp` | Local inference | Sequence Search | BLASTp performs local pairwise protein sequence alignment to report HSP identity, length, E-value, and bit score. |
| [MMseqs2](sequence_search/mmseqs/README.md) | `mmseqs` | Local inference | Sequence Search | MMseqs2 searches a query protein against an inline target collection using fast k-mer prefiltering and local alignment. |
| [HMMER](sequence_search/hmmsearch/README.md) | `hmmsearch` | Local inference | Sequence Search | HMMER builds a temporary profile HMM from an aligned protein set and scores target sequences for remote homology. |
