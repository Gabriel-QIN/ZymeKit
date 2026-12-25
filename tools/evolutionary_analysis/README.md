# Evolutionary Analysis

Conservation, phylogenetics, orthology, and sequence similarity networks. Contains **9 tools** across **4 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Evolutionary Conservation](evolutionary_conservation/README.md) | 2 | Site-specific evolutionary rate estimation and structural conservation mapping. |
| [Orthology & Genomic Context](orthology_and_genomic_context/README.md) | 3 | Phylogenetic orthology inference, eggNOG annotation, and genome neighborhood analysis. |
| [Phylogenetic Inference](phylogenetic_inference/README.md) | 2 | Maximum-likelihood and approximate-maximum-likelihood phylogenetic tree reconstruction. |
| [Sequence Similarity Networks](sequence_similarity_networks/README.md) | 2 | All-by-all sequence similarity network construction and Markov graph clustering. |

## Tools

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [ConSurf](evolutionary_conservation/consurf/README.md) | `consurf` | Evolutionary Conservation | ConSurf estimates evolutionary conservation at individual amino-acid or nucleotide positions across homologous sequences. |
| [Rate4Site](evolutionary_conservation/rate4site/README.md) | `rate4site` | Evolutionary Conservation | Rate4Site quantitatively computes site-specific evolutionary rates across a protein family (serving as the core computational engine behind ConSurf). |
| [OrthoFinder](orthology_and_genomic_context/orthofinder/README.md) | `orthofinder` | Orthology & Genomic Context | OrthoFinder is a fast, accurate, and comprehensive platform for comparative genomics and phylogenetic orthology inference. |
| [eggNOG-mapper](orthology_and_genomic_context/eggnog_mapper/README.md) | `eggnog_mapper` | Orthology & Genomic Context | eggNOG-mapper performs high-speed functional annotation using precomputed orthology assignments. |
| [EFI-GNT](orthology_and_genomic_context/efi_gnt/README.md) | `efi_gnt` | Orthology & Genomic Context | EFI-GNT (Enzyme Function Initiative – Genome Neighborhood Tool) pairs directly with EFI-EST to leverage the frequent co-localization of functionally related genes... |
| [IQ-TREE](phylogenetic_inference/iqtree/README.md) | `iqtree` | Phylogenetic Inference | IQ-TREE is a fast, accurate, stochastic maximum-likelihood (ML) software package for inferring phylogenetic trees from multiple sequence alignments. |
| [FastTree](phylogenetic_inference/fasttree/README.md) | `fasttree` | Phylogenetic Inference | FastTree infers approximately-maximum-likelihood phylogenetic trees from large multiple sequence alignments (MSAs). |
| [EFI-EST](sequence_similarity_networks/efi_est/README.md) | `efi_est` | Sequence Similarity Networks | EFI-EST (Enzyme Function Initiative – Enzyme Similarity Tool) constructs Sequence Similarity Networks (SSNs) for large protein families. |
| [MCL](sequence_similarity_networks/mcl/README.md) | `mcl` | Sequence Similarity Networks | The Markov Cluster Algorithm (MCL) is a fast, scalable, unsupervised graph clustering algorithm widely used for protein family partitioning and orthology clustering... |
