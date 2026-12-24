# Sequence Clustering

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

CD-HIT reports zero-based positions in the input. The cross-listed MMseqs2 page describes a search operation.

| Typical input | Information covered |
|---|---|
| Unaligned FASTA records | Cluster membership |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [MMseqs2](../sequence_search/mmseqs/README.md) (also in Sequence Search) | `mmseqs` | Search an inline protein FASTA collection with one supplied protein query. | [Sources](../sequence_search/mmseqs/links.yaml) · [License](../sequence_search/mmseqs/license.yaml) |
| [CD-HIT](cdhit/README.md) | `cdhit` | Cluster supplied rows with CD-HIT. Only equal-length records can share a cluster. | [Sources](cdhit/links.yaml) · [License](cdhit/license.yaml) |
