# Sequence Similarity Networks

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

EFI-EST summarizes a supplied network. MCL uses matrix row order to identify each vertex.

| Typical input | Information covered |
|---|---|
| Node and edge counts or an adjacency matrix | Network density or groups of vertices |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [EFI-EST](efi_est/README.md) | `efi_est` | Compute network density from node and edge counts with EFI-EST. Assumes one existing simple undirected network. | [Sources](efi_est/links.yaml) · [License](efi_est/license.yaml) |
| [MCL](mcl/README.md) | `mcl` | Cluster a nonnegative symmetric adjacency matrix. Returns zero-based vertex groups. | [Sources](mcl/links.yaml) · [License](mcl/license.yaml) |
