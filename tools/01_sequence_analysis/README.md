# Sequence Analysis

Search, alignment, clustering, metagenomic gene prediction, and protein language models. Contains **15 tools** across **5 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Metagenomic Gene Prediction](metagenomic_gene_prediction/README.md) | 1 | Fast metagenomic and genomic open reading frame (ORF) prediction and completeness checks. |
| [Protein Representation](protein_representation/README.md) | 6 | Pretrained protein language models for sequence, 3Di structural tokens, and trimodal embeddings. |
| [Sequence Alignment](sequence_alignment/README.md) | 3 | Multiple sequence alignment algorithms for protein families. |
| [Sequence Clustering](sequence_clustering/README.md) | 1 | Fast sequence redundancy reduction and homology clustering. |
| [Sequence Search](sequence_search/README.md) | 4 | Homology search against protein sequence databases and profile HMMs. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [Pyrodigal](metagenomic_gene_prediction/pyrodigal/README.md) | `pyrodigal` | Local inference | Metagenomic Gene Prediction | Predict prokaryotic and metagenomic open reading frames (ORFs), completeness flags, GC content, and translated protein sequences using Pyrodigal. |
| [ESM-2](protein_representation/esm2/README.md) | `esm2` | Local inference | Protein Representation | Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [ProtT5](protein_representation/prott5/README.md) | `prott5` | Local inference | Protein Representation | Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [SaProt](protein_representation/saprot/README.md) | `saprot` | Local inference | Protein Representation | Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length records without a model. Requires paired amino acid and 3Di letters. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with -- marking one gap. |
| [ProTrek](protein_representation/protrek/README.md) | `protrek` | Local inference | Protein Representation | Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [ESM3](protein_representation/esm3/README.md) | `esm3` | Local inference | Protein Representation | Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inference is unavailable in this MCP release. Use alignment_summary on two aligned rows with - marking one gap. |
| [ProstT5](protein_representation/prostt5/README.md) | `prostt5` | Local inference | Protein Representation | Translate between protein amino acid sequences and Foldseek 3Di structural tokens (aa_to_3di, 3di_to_aa) or compute 1,024-dimensional ProstT5 embeddings and pairwise similarity (embed) offline. |
| [MAFFT](sequence_alignment/mafft/README.md) | `mafft` | Local inference | Sequence Alignment | Align short protein sequences with MAFFT 7 and return gapped rows in input order. |
| [MUSCLE](sequence_alignment/muscle/README.md) | `muscle` | Local inference | Sequence Alignment | Align short protein records with MUSCLE 5 and restore input order after a single replicate. |
| [Clustal Omega](sequence_alignment/clustalo/README.md) | `clustalo` | Local inference | Sequence Alignment | Compute an ordered protein alignment with Clustal Omega and optional iterative refinement. |
| [CD-HIT](sequence_clustering/cdhit/README.md) | `cdhit` | Local inference | Sequence Clustering | Cluster supplied rows with CD-HIT. Only equal-length records can share a cluster. |
| [BLASTp](sequence_search/blastp/README.md) | `blastp` | Local inference | Sequence Search | Pairwise BLASTp on two supplied strings, no external database. |
| [MMseqs2](sequence_search/mmseqs/README.md) | `mmseqs` | Local inference | Sequence Search | Search an inline protein FASTA collection with one supplied protein query. |
| [HMMER](sequence_search/hmmsearch/README.md) | `hmmsearch` | Local inference | Sequence Search | Score supplied targets against a temporary profile built from an existing alignment. |
| [DIAMOND](sequence_search/diamond/README.md) | `diamond` | Local inference | Sequence Search | Fast protein homology alignment using DIAMOND (makedb + blastp) on inline sequences or FASTA files. |
