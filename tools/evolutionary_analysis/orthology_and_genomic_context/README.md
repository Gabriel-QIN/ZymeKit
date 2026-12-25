# Orthology & Genomic Context

Phylogenetic orthology inference, eggNOG annotation, and genome neighborhood analysis.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [OrthoFinder](orthofinder/README.md) | `orthofinder` | Local inference | CPU | Infers cross-species orthogroups from protein FASTA proteomes with OrthoFinder or validates and summarizes an existing Orthogroups.GeneCount.tsv report. |
| [eggNOG-mapper](eggnog_mapper/README.md) | `eggnog_mapper` | Report reader | CPU | Parses existing eggNOG-mapper 2.1 annotation tables to count populated and missing entries across Description, GOs, EC, Preferred_name, and PFAMs. |
| [EFI-GNT](efi_gnt/README.md) | `efi_gnt` | Report reader | CPU | Reads supplied Genome Neighborhood Diagram records with the EFI-GNT Perl GND reader to count neighbor observations per item without database lookup. |
