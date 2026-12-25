# Protein Design

De novo generative backbone and binder design workflows.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [RFdiffusion](rfdiffusion/README.md) | `rfdiffusion` | Local inference | CPU · GPU | RFdiffusion is an SE(3) denoising diffusion model that generates de novo protein backbones for scaffolds, oligomers, and motif-conditioned designs. |
| [RFD4-Proteina](rfd4_proteina/README.md) | `rfd4_proteina` | Catalog entry | CPU | RFD4-Proteina is a catalog-only protein backbone design entry with a read-only MCP catalog health helper and no executable inference API yet. |
| [BindCraft2](bindcraft2/README.md) | `bindcraft2` | Standalone only | CPU | BindCraft2 is an automated binder design pipeline combining AlphaFold 2 hallucination, ProteinMPNN redesign, and refolding filters for ranked complexes. |
| [BoltzGen](boltzgen/README.md) | `boltzgen` | Local inference | CPU | BoltzGen is an all-atom diffusion pipeline that designs protein, peptide, nanobody, antibody CDR, and small-molecule binders from YAML specifications. |
