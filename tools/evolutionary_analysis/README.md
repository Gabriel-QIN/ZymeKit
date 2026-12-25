# Evolutionary Analysis

Conservation, phylogenetics, orthology, and sequence similarity networks. Contains **9 tools** across **4 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Evolutionary Conservation](evolutionary_conservation/README.md) | 2 | Site-specific evolutionary rate estimation and structural conservation mapping. |
| [Orthology & Genomic Context](orthology_and_genomic_context/README.md) | 3 | Phylogenetic orthology inference, eggNOG annotation, and genome neighborhood analysis. |
| [Phylogenetic Inference](phylogenetic_inference/README.md) | 2 | Maximum-likelihood and approximate-maximum-likelihood phylogenetic tree reconstruction. |
| [Sequence Similarity Networks](sequence_similarity_networks/README.md) | 2 | All-by-all sequence similarity network construction and Markov graph clustering. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [ConSurf](evolutionary_conservation/consurf/README.md) | `consurf` | Report reader | Evolutionary Conservation | Parses aligned protein sequences with ConSurf's MSA parser to count rows, columns, invariant columns, and gapped columns without rate estimation. |
| [Rate4Site](evolutionary_conservation/rate4site/README.md) | `rate4site` | Local inference | Evolutionary Conservation | Estimates site-specific evolutionary rates and credibility intervals across aligned proteins using Rate4Site in Empirical Bayesian mode. |
| [OrthoFinder](orthology_and_genomic_context/orthofinder/README.md) | `orthofinder` | Local inference | Orthology & Genomic Context | Infers cross-species orthogroups from protein FASTA proteomes with OrthoFinder or validates and summarizes an existing Orthogroups.GeneCount.tsv report. |
| [eggNOG-mapper](orthology_and_genomic_context/eggnog_mapper/README.md) | `eggnog_mapper` | Report reader | Orthology & Genomic Context | Parses existing eggNOG-mapper 2.1 annotation tables to count populated and missing entries across Description, GOs, EC, Preferred_name, and PFAMs. |
| [EFI-GNT](orthology_and_genomic_context/efi_gnt/README.md) | `efi_gnt` | Report reader | Orthology & Genomic Context | Reads supplied Genome Neighborhood Diagram records with the EFI-GNT Perl GND reader to count neighbor observations per item without database lookup. |
| [IQ-TREE](phylogenetic_inference/iqtree/README.md) | `iqtree` | Local inference | Phylogenetic Inference | Infers maximum-likelihood protein phylogenetic trees with IQ-TREE using fixed LG, JTT, or WAG models with optional empirical frequencies and gamma rates. |
| [FastTree](phylogenetic_inference/fasttree/README.md) | `fasttree` | Local inference | Phylogenetic Inference | Infers approximately-maximum-likelihood protein phylogenetic trees with FastTree using JTT, WAG, or LG models, CAT rates, and SH-like local support. |
| [EFI-EST](sequence_similarity_networks/efi_est/README.md) | `efi_est` | Report reader | Sequence Similarity Networks | Computes sequence similarity network density (convergence ratio) from node and edge counts using EFI-EST's pyEFI statistics module. |
| [MCL](sequence_similarity_networks/mcl/README.md) | `mcl` | Local inference | Sequence Similarity Networks | Partitions weighted symmetric adjacency matrices into vertex clusters using the Markov Cluster Algorithm with configurable inflation and expansion. |
