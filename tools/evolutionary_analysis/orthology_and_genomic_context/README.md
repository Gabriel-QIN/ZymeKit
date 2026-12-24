# Orthology & Genomic Context

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

These readers summarize existing records. Their tests cover file interpretation and counting.

| Typical input | Information covered |
|---|---|
| Gene count tables, annotation exports or neighborhood records | Group totals, field coverage or neighbor counts |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [OrthoFinder](orthofinder/README.md) | `orthofinder` | Validate group totals and summarize an existing OrthoFinder GeneCount table. | [Sources](orthofinder/links.yaml) · [License](orthofinder/license.yaml) |
| [eggNOG-mapper](eggnog_mapper/README.md) | `eggnog_mapper` | Measure field completeness in an existing eggNOG-mapper annotations file. | [Sources](eggnog_mapper/links.yaml) · [License](eggnog_mapper/license.yaml) |
| [EFI-GNT](efi_gnt/README.md) | `efi_gnt` | Count supplied neighbor observations using the EFI-GNT GND reader. Returns one count per input record without inferring new neighbors. | [Sources](efi_gnt/links.yaml) · [License](efi_gnt/license.yaml) |
