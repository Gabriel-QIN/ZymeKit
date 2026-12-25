# Protein Family Classification

Curated domain, fold, and enzyme family databases and scanners.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [InterProScan](interproscan/README.md) | `interproscan` | Report reader | CPU | InterProScan summarizes match locations by member database in InterProScan TSV exports, with optional standalone Nextflow scanning in Python. |
| [Pfam](pfam/README.md) | `pfam` | Database lookup | CPU | Pfam retrieves Pfam-A 39.0 protein family metadata by accession from a local snapshot without running HMM searches or network requests. |
| [dbCAN](dbcan/README.md) | `dbcan` | Local inference | CPU | dbCAN annotates carbohydrate-active enzymes from protein FASTA sequences into CAZy families and summarizes consensus counts from overview tables. |
| [MEROPS](merops/README.md) | `merops` | Database lookup | CPU | MEROPS looks up peptidase family and subfamily reference records by family code from a local MEROPS snapshot. |
| [ESTHER](esther/README.md) | `esther` | Database lookup | CPU | ESTHER lists alpha/beta-hydrolase superfamily family names matching a given prefix from a local ESTHER catalog snapshot. |
| [CAZy](cazy/README.md) | `cazy` | Database lookup | CPU | CAZy retrieves carbohydrate-active enzyme family cross-references and substrate mappings from a local dbCAN subset table. |
| [PANTHER](panther/README.md) | `panther` | Database lookup | CPU | PANTHER reads PANTHER 17.0 PAINT phylogenetic annotation records for three bundled local protein families. |
| [CATH](cath/README.md) | `cath` | Database lookup | CPU | CATH looks up local CATH 4.3.0 hierarchical structural domain classifications by PDB identifier. |
| [SCOPe](scope/README.md) | `scope` | Database lookup | CPU | SCOPe retrieves local SCOPe 2.08 structural domain classifications for a given PDB identifier. |
