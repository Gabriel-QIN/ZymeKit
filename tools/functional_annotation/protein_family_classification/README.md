# Protein Family Classification

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The reference snapshots have different release dates and coverage. InterProScan and dbCAN examples read existing reports.

| Typical input | Information covered |
|---|---|
| Family accessions, structure IDs or exported annotations | Family metadata and match summaries |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [InterProScan](interproscan/README.md) | `interproscan` | Count match locations by analysis in a protein TSV export. | [Sources](interproscan/links.yaml) · [License](interproscan/license.yaml) |
| [Pfam](pfam/README.md) | `pfam` | Read Pfam-A 39.0 family metadata by accession. | [Sources](pfam/links.yaml) · [License](pfam/license.yaml) |
| [dbCAN](dbcan/README.md) | `dbcan` | Count normalized family calls from an existing dbCAN overview table. | [Sources](dbcan/links.yaml) · [License](dbcan/license.yaml) |
| [MEROPS](merops/README.md) | `merops` | MEROPS family and subfamily examples. | [Sources](merops/links.yaml) · [License](merops/license.yaml) |
| [ESTHER](esther/README.md) | `esther` | ESTHER family names by prefix. | [Sources](esther/links.yaml) · [License](esther/license.yaml) |
| [CAZy](cazy/README.md) | `cazy` | CAZy family cross-references in the local dbCAN subset. | [Sources](cazy/links.yaml) · [License](cazy/license.yaml) |
| [PANTHER](panther/README.md) | `panther` | PAINT annotations for three local PANTHER families only. | [Sources](panther/links.yaml) · [License](panther/license.yaml) |
| [CATH](cath/README.md) | `cath` | Read local CATH 4.3.0 domain classes. | [Sources](cath/links.yaml) · [License](cath/license.yaml) |
| [SCOPe](scope/README.md) | `scope` | Read SCOPe domain assignments by PDB ID. | [Sources](scope/links.yaml) · [License](scope/license.yaml) |
