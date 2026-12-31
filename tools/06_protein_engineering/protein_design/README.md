# Protein Design

De novo generative backbone, catalytic-motif scaffolding, and binder design workflows.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [RFdiffusion](rfdiffusion/README.md) | `rfdiffusion` | Local inference | CPU · GPU | Generate de novo protein backbones using RFdiffusion (scripts/run_inference.py with Base_ckpt.pt) inside an isolated temporary directory. |
| [RFD4-Proteina](rfd4_proteina/README.md) | `rfd4_proteina` | Catalog entry | CPU · GPU | All-atom biomolecular structure design (monomers, motif scaffolding, and ligand/protein binders) using RFD4-Proteina flow matching. |
| [BindCraft2](bindcraft2/README.md) | `bindcraft2` | Local inference | CPU · GPU | De novo protein, peptide, and scaffolded binder design using BindCraft2 (AlphaFold2 gradient hallucination + ProteinMPNN redesign + AF2 refolding). |
| [BoltzGen](boltzgen/README.md) | `boltzgen` | Local inference | CPU | Standalone API contract for BoltzGen universal binder design (protein, peptide, nanobody, and small-molecule binders). |
| [Riff-Diff](riff_diff/README.md) | `riff_diff` | Local inference | CPU | Prepare catalytic inverse-rotamer motif assemblies, Rosetta ligand params, and RFdiffusion scaffold contigs using Riff-Diff. |
