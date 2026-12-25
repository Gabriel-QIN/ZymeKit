# Sequence Analysis

Search, alignment, clustering, and protein language models. Contains **12 tools** across **4 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Protein Representation](protein_representation/README.md) | 5 | Pretrained protein language models for sequence, structure, and trimodal embeddings. |
| [Sequence Alignment](sequence_alignment/README.md) | 3 | Multiple sequence alignment algorithms for protein families. |
| [Sequence Clustering](sequence_clustering/README.md) | 1 | Fast sequence redundancy reduction and homology clustering. |
| [Sequence Search](sequence_search/README.md) | 3 | Homology search against protein sequence databases and profile HMMs. |

## Tools

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [ESM-2](protein_representation/esm2/README.md) | `esm2` | Protein Representation | ESM-2 is a family of Transformer protein language models pretrained with masked language modeling on UniRef50 that captures evolutionary, structural, and functional... |
| [ProtT5](protein_representation/prott5/README.md) | `prott5` | Protein Representation | Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. |
| [SaProt](protein_representation/saprot/README.md) | `saprot` | Protein Representation | SaProt is a structure-aware protein language model trained with a joint vocabulary that pairs each amino acid letter with its Foldseek 3Di structural conformation... |
| [ProTrek](protein_representation/protrek/README.md) | `protrek` | Protein Representation | ProTrek is a tri-modal protein language model that aligns protein sequence, 3D structure, and natural-language function encoders into a shared unit-normalized... |
| [ESM3](protein_representation/esm3/README.md) | `esm3` | Protein Representation | ESM3 is a frontier multimodal generative protein language model jointly trained across sequence, 3D structure, and functional annotation tracks. |
| [MAFFT](sequence_alignment/mafft/README.md) | `mafft` | Sequence Alignment | MAFFT (Multiple Alignment using Fast Fourier Transform) is a fast, high-accuracy multiple sequence alignment tool that excels across both closely related families... |
| [MUSCLE](sequence_alignment/muscle/README.md) | `muscle` | Sequence Alignment | Muscle is widely-used software for making multiple alignments of biological sequences. |
| [Clustal Omega](sequence_alignment/clustalo/README.md) | `clustalo` | Sequence Alignment | Clustal Omega is a scalable progressive multiple sequence alignment (MSA) program that pairs k-tuple/mBed guide trees with hidden Markov model (HMM) profile-profile alignment. |
| [CD-HIT](sequence_clustering/cdhit/README.md) | `cdhit` | Sequence Clustering | CD-HIT is a fast greedy clustering tool widely used to reduce sequence redundancy and construct non-redundant protein benchmark sets. |
| [BLASTp](sequence_search/blastp/README.md) | `blastp` | Sequence Search | BLASTp (Basic Local Alignment Search Tool for proteins) is the standard heuristic algorithm for detecting local regions of amino acid sequence similarity between... |
| [MMseqs2](sequence_search/mmseqs/README.md) | `mmseqs` | Sequence Search | MMseqs2 (Many-against-Many sequence searching) is an ultra-fast, sensitive sequence search and clustering suite designed to scale homology detection to massive... |
| [HMMER](sequence_search/hmmsearch/README.md) | `hmmsearch` | Sequence Search | HMMER (hmmsearch) builds probabilistic profile hidden Markov models (profile HMMs) from multiple sequence alignments and searches protein target sequences for... |
