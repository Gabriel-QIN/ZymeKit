# Molecular Docking

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

File handling and built-in table inspection have narrower scope than a docking calculation. Check the operation listed in the audit.

| Typical input | Information covered |
|---|---|
| Molecular files or software reference tables | Pose records and tool-specific metadata |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [AutoDock Vina](autodock_vina/README.md) | `autodock_vina` | Split a supplied PDBQT ensemble using AutoDock Vina's vina_split utility. | [Sources](autodock_vina/links.yaml) · [License](autodock_vina/license.yaml) |
| [GNINA](gnina/README.md) | `gnina` | Inspect the built-in GNINA atom type or term table. Optionally select a name prefix. | [Sources](gnina/links.yaml) · [License](gnina/license.yaml) |
