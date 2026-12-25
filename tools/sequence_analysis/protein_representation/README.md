# Protein Representation

Pretrained protein language models for sequence, 3Di structural tokens, and trimodal embeddings.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ESM-2](esm2/README.md) | `esm2` | Local inference | CPU · GPU | Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [ProtT5](prott5/README.md) | `prott5` | Local inference | CPU · GPU | Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [SaProt](saprot/README.md) | `saprot` | Local inference | CPU · GPU | Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length records without a model. Requires paired amino acid and 3Di letters. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with -- marking one gap. |
| [ProTrek](protrek/README.md) | `protrek` | Local inference | CPU · GPU | Compute a whole-record ProTrek embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. |
| [ESM3](esm3/README.md) | `esm3` | Local inference | CPU · GPU | Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inference is unavailable in this MCP release. Use alignment_summary on two aligned rows with - marking one gap. |
| [ProstT5](prostt5/README.md) | `prostt5` | Local inference | CPU · GPU | Translate between protein amino acid sequences and Foldseek 3Di structural tokens (aa_to_3di, 3di_to_aa) or compute 1,024-dimensional ProstT5 embeddings and pairwise similarity (embed) offline. |
