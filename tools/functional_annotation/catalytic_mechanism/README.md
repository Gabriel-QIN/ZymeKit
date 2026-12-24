# Catalytic Mechanism

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

Each lookup covers selected fields from one data source. A missing record may reflect incomplete snapshot coverage.

| Typical input | Information covered |
|---|---|
| EC numbers or source-specific reaction identifiers | Reaction names, classification and reference counts |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [M-CSA](../catalytic_site_annotation/mcsa/README.md) (also in Catalytic Site Annotation) | `mcsa` | M-CSA ID to EC number via the EnzyMM cross-reference only. | [Sources](../catalytic_site_annotation/mcsa/links.yaml) · [License](../catalytic_site_annotation/mcsa/license.yaml) |
| [Rhea](rhea/README.md) | `rhea` | Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC entries. | [Sources](rhea/links.yaml) · [License](rhea/license.yaml) |
| [BRENDA](brenda/README.md) | `brenda` | Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. | [Sources](brenda/links.yaml) · [License](brenda/license.yaml) |
| [SABIO-RK](sabio_rk/README.md) | `sabio_rk` | Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. | [Sources](sabio_rk/links.yaml) · [License](sabio_rk/license.yaml) |
| [KEGG Reaction](kegg_reaction/README.md) | `kegg_reaction` | Read a KEGG reaction title and optionally preserve the complete description from a local list. | [Sources](kegg_reaction/links.yaml) · [License](kegg_reaction/license.yaml) |
