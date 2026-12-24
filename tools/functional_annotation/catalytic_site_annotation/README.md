# Catalytic Site Annotation

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The M-CSA lookup returns an existing EC cross-reference. Its output does not locate a residue in a structure.

| Typical input | Information covered |
|---|---|
| A PDB file or an M-CSA identifier | EnzyMM report counts and M-CSA to EC cross-references |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [EnzyMM](enzymm/README.md) | `enzymm` | Count aggregate output records from a local EnzyMM container on one existing PDB file. | [Sources](enzymm/links.yaml) · [License](enzymm/license.yaml) |
| [M-CSA](mcsa/README.md) | `mcsa` | M-CSA ID to EC number via the EnzyMM cross-reference only. | [Sources](mcsa/links.yaml) · [License](mcsa/license.yaml) |
