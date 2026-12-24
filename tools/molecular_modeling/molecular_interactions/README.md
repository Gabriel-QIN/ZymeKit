# Molecular Interactions

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

PLIP reads a supplied PDB model. ProLIF uses molecules in a shared coordinate frame. The counts depend on the interaction definitions.

| Typical input | Information covered |
|---|---|
| A coordinate model or a pair of MOL2 files | Site and contact counts |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [PLIP](plip/README.md) | `plip` | Count sites and interactions in a PLIP XML report for one existing PDB model. | [Sources](plip/links.yaml) · [License](plip/license.yaml) |
| [ProLIF](prolif/README.md) | `prolif` | Count ProLIF contacts between two supplied MOL2 or SDF molecules sharing one coordinate frame. | [Sources](prolif/links.yaml) · [License](prolif/license.yaml) |
