# Molecular Dynamics

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

OpenMM inspects topology and GROMACS checks coordinate frames. These examples do not run a simulation.

| Typical input | Information covered |
|---|---|
| PDB coordinates | Topology metadata or frame checks |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [OpenMM](openmm/README.md) | `openmm` | Read PDB or mmCIF topology and one model’s coordinate bounds in OpenMM. No simulation. | [Sources](openmm/links.yaml) · [License](openmm/license.yaml) |
| [GROMACS](gromacs/README.md) | `gromacs` | Read GROMACS frame counts for an existing PDB or GRO file with gmx check. | [Sources](gromacs/links.yaml) · [License](gromacs/license.yaml) |
