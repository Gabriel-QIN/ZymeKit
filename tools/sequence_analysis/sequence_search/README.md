# Sequence Search

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The examples compare supplied records. A result index refers to the target order in the input file.

| Typical input | Information covered |
|---|---|
| Protein records or an existing alignment with target sequences | Alignment hits and scores |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [BLASTp](blastp/README.md) | `blastp` | Pairwise BLASTp on two supplied strings, no external database. | [Sources](blastp/links.yaml) · [License](blastp/license.yaml) |
| [MMseqs2](mmseqs/README.md) | `mmseqs` | Search an inline protein FASTA collection with one supplied protein query. | [Sources](mmseqs/links.yaml) · [License](mmseqs/license.yaml) |
| [HMMER](hmmsearch/README.md) | `hmmsearch` | Score supplied targets against a temporary profile built from an existing alignment. | [Sources](hmmsearch/links.yaml) · [License](hmmsearch/license.yaml) |
