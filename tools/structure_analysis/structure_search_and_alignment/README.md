# Structure Search & Alignment

[Module](../README.md) · [All modules](../../README.md) · [Verification](../../../TOOL_AUDIT.md)

TM-align, US-align and FoldMason accept PDB and mmCIF coordinates, including mixed pairs. TM-Vec compares two sequence representations. Its score is distinct from a TM-score measured on coordinates. Indexed retrieval remains untested.

| Typical input | Information covered |
|---|---|
| Coordinate files or a pair of sequences | Structural alignments and pairwise similarity scores |

## Toolkits

Open a toolkit README to check its installation requirements and current scope. For a local deployment, see [environment setup](../../../CONTRIBUTING.md#environments) and the [example formats](../../../examples/README.md).

| Toolkit | Local key | Default Python operation | References |
|---|---|---|---|
| [Foldseek](foldseek/README.md) | `foldseek` | Compare two supplied PDB structures using Foldseek easy-search. | [Sources](foldseek/links.yaml) · [License](foldseek/license.yaml) |
| [DALI](dali/README.md) | `dali` | Compare a single chain from each of two PDB inputs. | [Sources](dali/links.yaml) · [License](dali/license.yaml) |
| [TM-align](tm_align/README.md) | `tm_align` | Compare the first protein segment of two PDB or mmCIF records with TM-align. Return ordered length-normalized TM-scores, aligned length and RMSD. | [Sources](tm_align/links.yaml) · [License](tm_align/license.yaml) |
| [US-align](usalign/README.md) | `usalign` | Compare one selected chain from each of two supplied PDB or mmCIF records with US-align. Return TM-scores, model lengths, fitted RMSD and identity. | [Sources](usalign/links.yaml) · [License](usalign/license.yaml) |
| [TM-Vec](tmvec/README.md) | `tmvec` | Compute TM-Vec cosine similarity and distance between two existing records. No database search. | [Sources](tmvec/links.yaml) · [License](tmvec/license.yaml) |
| [FoldMason](foldmason/README.md) | `foldmason` | Align two inline PDB or mmCIF structures and return amino acid FASTA. | [Sources](foldmason/links.yaml) · [License](foldmason/license.yaml) |
