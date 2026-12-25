# Protein Family Classification

Curated domain, CAZyme, plastic-active enzyme, peptidase, and biosynthetic cluster scanners and databases.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [InterProScan](interproscan/README.md) | `interproscan` | Report reader | CPU | Count match locations by analysis in a protein TSV export. |
| [Pfam](pfam/README.md) | `pfam` | Database lookup | CPU | Read Pfam-A 39.0 family metadata by accession. |
| [dbCAN](dbcan/README.md) | `dbcan` | Local inference | CPU | Run real dbCAN CAZyme annotation on protein FASTA or summarize an existing overview.tsv report. |
| [MEROPS](merops/README.md) | `merops` | Database lookup | CPU | MEROPS family and subfamily examples. |
| [ESTHER](esther/README.md) | `esther` | Database lookup | CPU | ESTHER family names by prefix. |
| [CAZy](cazy/README.md) | `cazy` | Database lookup | CPU | CAZy family cross-references in the local dbCAN subset. |
| [PANTHER](panther/README.md) | `panther` | Database lookup | CPU | PAINT annotations for three local PANTHER families only. |
| [CATH](cath/README.md) | `cath` | Database lookup | CPU | Read local CATH 4.3.0 domain classes. |
| [SCOPe](scope/README.md) | `scope` | Database lookup | CPU | Read SCOPe domain assignments by PDB ID. |
| [PAZy](pazy/README.md) | `pazy` | Database lookup | CPU | Offline PAZy (Plastics-Active Enzymes Database) lookup, metadata filter, and sequence similarity search. |
| [antiSMASH](antismash/README.md) | `antismash` | Local inference | CPU | Detect and annotate biosynthetic gene clusters (BGCs) with antiSMASH 7.x or inspect existing antiSMASH JSON/GenBank reports. |
