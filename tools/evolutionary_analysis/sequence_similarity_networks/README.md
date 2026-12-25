# Sequence Similarity Networks

All-by-all sequence similarity network construction and Markov graph clustering.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [EFI-EST](efi_est/README.md) | `efi_est` | Report reader | CPU | Computes sequence similarity network density (convergence ratio) from node and edge counts using EFI-EST's pyEFI statistics module. |
| [MCL](mcl/README.md) | `mcl` | Local inference | CPU | Partitions weighted symmetric adjacency matrices into vertex clusters using the Markov Cluster Algorithm with configurable inflation and expansion. |
