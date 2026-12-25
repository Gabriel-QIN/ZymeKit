# Protein Representation

Pretrained protein language models for sequence, structure, and trimodal embeddings.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ESM-2](esm2/README.md) | `esm2` | Local inference | CPU · GPU | ESM-2 computes pooled protein language model embeddings and pairwise cosine or Euclidean similarity from amino acid sequences. |
| [ProtT5](prott5/README.md) | `prott5` | Local inference | CPU · GPU | ProtT5 computes 1,024-dimensional mean-pooled T5 encoder embeddings and pairwise sequence similarity with rare-residue normalization. |
| [SaProt](saprot/README.md) | `saprot` | Local inference | CPU · GPU | SaProt encodes paired amino acid and Foldseek 3Di structural tokens into structure-aware protein embeddings and pairwise similarity. |
| [ProTrek](protrek/README.md) | `protrek` | Local inference | CPU · GPU | ProTrek computes 1,024-dimensional contrastive sequence embeddings and temperature-scaled pairwise similarity using its sequence encoder. |
| [ESM3](esm3/README.md) | `esm3` | Local inference | CPU · GPU | ESM3 provides local sequence-track tokenization and comparison via MCP, with pooled Open Small embeddings available in Python when weights are installed. |
