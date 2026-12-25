# Evolutionary Analysis

Conservation, phylogenetics, ancestral reconstruction, orthology, and sequence similarity networks. Contains **11 tools** across **5 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Ancestral Sequence Reconstruction](ancestral_sequence_reconstruction/README.md) | 2 | Joint and marginal ancestral sequence reconstruction and indel modeling across enzyme phylogenies. |
| [Evolutionary Conservation](evolutionary_conservation/README.md) | 2 | Site-specific evolutionary rate estimation and structural conservation mapping. |
| [Orthology & Genomic Context](orthology_and_genomic_context/README.md) | 3 | Phylogenetic orthology inference, eggNOG annotation, and genome neighborhood analysis. |
| [Phylogenetic Inference](phylogenetic_inference/README.md) | 2 | Maximum-likelihood and approximate-maximum-likelihood phylogenetic tree reconstruction. |
| [Sequence Similarity Networks](sequence_similarity_networks/README.md) | 2 | All-by-all sequence similarity network construction and Markov graph clustering. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [GRASP](ancestral_sequence_reconstruction/grasp/README.md) | `grasp` | Local inference | Ancestral Sequence Reconstruction | Infer ancestral protein sequences and Partial Order Graph (POG) indel histories with GRASP. |
| [FireProt-ASR](ancestral_sequence_reconstruction/fireprot_asr/README.md) | `fireprot_asr` | Local inference | Ancestral Sequence Reconstruction | Automated FireProt-ASR ancestral sequence reconstruction pipeline orchestrating sequence dereplication, MAFFT alignment, IQ-TREE ML phylogeny with empirical Bayes ASR, clade gap handling, and ancestral candidate ranking. |
| [ConSurf](evolutionary_conservation/consurf/README.md) | `consurf` | Report reader | Evolutionary Conservation | Summarize alignment columns with the ConSurf MSA parser. Counts describe the input and do not estimate evolutionary rates. |
| [Rate4Site](evolutionary_conservation/rate4site/README.md) | `rate4site` | Local inference | Evolutionary Conservation | Summarize relative evolutionary rates from a supplied alignment. |
| [OrthoFinder](orthology_and_genomic_context/orthofinder/README.md) | `orthofinder` | Local inference | Orthology & Genomic Context | Run real OrthoFinder orthogroup inference on species FASTA proteomes or inspect an existing GeneCount table. |
| [eggNOG-mapper](orthology_and_genomic_context/eggnog_mapper/README.md) | `eggnog_mapper` | Report reader | Orthology & Genomic Context | Measure field completeness in an existing eggNOG-mapper annotations file. |
| [EFI-GNT](orthology_and_genomic_context/efi_gnt/README.md) | `efi_gnt` | Report reader | Orthology & Genomic Context | Count supplied neighbor observations using the EFI-GNT GND reader. Returns one count per input record without inferring new neighbors. |
| [IQ-TREE](phylogenetic_inference/iqtree/README.md) | `iqtree` | Local inference | Phylogenetic Inference | Infer a protein tree with IQ-TREE. Return Newick and branch lengths for the supplied alignment. |
| [FastTree](phylogenetic_inference/fasttree/README.md) | `fasttree` | Local inference | Phylogenetic Inference | Infer a protein tree with FastTree. Return Newick, branch lengths and available local support. |
| [EFI-EST](sequence_similarity_networks/efi_est/README.md) | `efi_est` | Report reader | Sequence Similarity Networks | Compute network density from node and edge counts with EFI-EST. Assumes one existing simple undirected network. |
| [MCL](sequence_similarity_networks/mcl/README.md) | `mcl` | Local inference | Sequence Similarity Networks | Cluster a nonnegative symmetric adjacency matrix. Returns zero-based vertex groups. |
