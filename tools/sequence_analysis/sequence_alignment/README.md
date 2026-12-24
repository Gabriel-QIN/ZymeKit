# Sequence Alignment

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

The pairwise operation accepts two records. The multiple-alignment tools preserve input order in their returned rows.

| Typical input | Information covered |
|---|---|
| Two or more unaligned protein sequences | Aligned rows with gaps |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [MAFFT](mafft/README.md) | `mafft` | Align short protein sequences with MAFFT 7 and return gapped rows in input order. | [Sources](mafft/links.yaml) · [License](mafft/license.yaml) |
| [MUSCLE](muscle/README.md) | `muscle` | Align short protein records with MUSCLE 5 and restore input order after a single replicate. | [Sources](muscle/links.yaml) · [License](muscle/license.yaml) |
| [Clustal Omega](clustalo/README.md) | `clustalo` | Compute an ordered protein alignment with Clustal Omega and optional iterative refinement. | [Sources](clustalo/links.yaml) · [License](clustalo/license.yaml) |
| [Pairwise alignment](biotite_pairwise/README.md) | `biotite_pairwise` | Compute a global pairwise protein alignment and native score using Biotite. | [Sources](biotite_pairwise/links.yaml) · [License](biotite_pairwise/license.yaml) |
