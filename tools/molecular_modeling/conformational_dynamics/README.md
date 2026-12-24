# Conformational Dynamics

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The ProDy example reports atom and chain counts. A single coordinate snapshot cannot establish time-dependent behavior.

| Typical input | Information covered |
|---|---|
| Coordinates or conformational ensembles | Structure summaries and motion descriptors |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [ProDy](prody/README.md) | `prody` | Count atoms, chains and residues from one PDB model using ProDy chain and atom filters. | [Sources](prody/links.yaml) · [License](prody/license.yaml) |
| [BioEmu](bioemu/README.md) | `bioemu` | Read and rewrap plain protein FASTA records, reporting IDs and lengths. File handling only. No BioEmu model inference. | [Sources](bioemu/links.yaml) · [License](bioemu/license.yaml) |
| [BioEmu2](bioemu2/README.md) | `bioemu2` | Inspect an existing BioEmu2 topology.cif and samples.xtc pair. Check every frame and report coordinate bounds for the selected stride. No model execution. | [Sources](bioemu2/links.yaml) · [License](bioemu2/license.yaml) |
