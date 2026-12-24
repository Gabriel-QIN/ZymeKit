# Protein Representation

Part of **[Sequence Analysis](../README.md)**.

Protein language models (PLMs) learn evolutionary, structural, and functional patterns directly from millions of unlabeled amino-acid sequences (and optionally 3D structure or text). **Generating protein representations** maps each residue or whole protein into dense numerical embeddings that power homology search, zero-shot mutation scoring, clustering, and downstream property prediction without task-specific retraining.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [esm2](esm2/README.md) | `esm2` | Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length record... |
| [esm3](esm3/README.md) | `esm3` | Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inferen... |
| [protrek](protrek/README.md) | `protrek` | Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length reco... |
| [protrek_text](protrek_text/README.md) | `protrek_text` | — |
| [protrek_text_reference_search](protrek_text_reference_search/README.md) | `protrek_text_reference_search` | — |
| [prott5](prott5/README.md) | `prott5` | Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-... |
| [saprot](saprot/README.md) | `saprot` | Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length recor... |
