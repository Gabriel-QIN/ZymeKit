# Cofactor Prediction & Annotation

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

DISCODE computes two cofactor decisions. UniProt reads a local Swiss-Prot header. InterProScan reads an existing TSV export.

| Typical input | Information covered |
|---|---|
| A supplied sequence, an accession or an existing report | Whole-record cofactor decisions, header fields or report counts |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [InterProScan](../protein_family_classification/interproscan/README.md) (also in Protein Family Classification) | `interproscan` | Count match locations by analysis in a protein TSV export. | [Sources](../protein_family_classification/interproscan/links.yaml) · [License](../protein_family_classification/interproscan/license.yaml) |
| [DISCODE](discode/README.md) | `discode` | Classify a supplied protein record with the local DISCODE cofactor classifier. Return only the two independent NAD and NADP decisions. | [Sources](discode/links.yaml) · [License](discode/license.yaml) |
| [UniProt](uniprot_function_search/README.md) | `uniprot_function_search` (web ID `uniprot`) | Local Swiss-Prot header by accession only. | [Sources](uniprot_function_search/links.yaml) · [License](uniprot_function_search/license.yaml) |
