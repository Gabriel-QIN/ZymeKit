# Sequence Similarity Networks

Part of **[Evolutionary Analysis](../README.md)**.

Sequence similarity networks (SSNs) represent proteins as nodes and pairwise similarity scores as edges. **SSN construction and graph clustering** let researchers visualize large enzyme superfamilies interactively and partition them into isofunctional subfamilies.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [efi_est](efi_est/README.md) | `efi_est` | Compute network density from node and edge counts with EFI-EST. Assumes one existing simple undirected network. |
| [mcl](mcl/README.md) | `mcl` | Cluster a nonnegative symmetric adjacency matrix. Returns zero-based vertex groups. |
