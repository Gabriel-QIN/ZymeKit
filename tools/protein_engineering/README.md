# Protein Engineering

Inverse folding, mutation stability effects, and de novo protein design. Contains **15 tools** across **3 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Inverse Folding](inverse_folding/README.md) | 7 | 3D backbone- and ligand-conditioned amino-acid sequence design. |
| [Mutation Effects](mutation_effects/README.md) | 4 | Zero-shot fitness scoring and mutation-induced stability change (ΔΔG) prediction. |
| [Protein Design](protein_design/README.md) | 4 | De novo generative backbone and binder design workflows. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [ProteinMPNN](inverse_folding/proteinmpnn/README.md) | `proteinmpnn` | Local inference | Inverse Folding | ProteinMPNN is an autoregressive graph neural network that designs foldable amino-acid sequences for monomeric and multi-chain protein backbones. |
| [LigandMPNN](inverse_folding/ligandmpnn/README.md) | `ligandmpnn` | Local inference | Inverse Folding | LigandMPNN is an atomic-context-aware inverse-folding network that designs protein sequences conditioned on bound ligands, cofactors, and metal ions. |
| [SolubleMPNN](inverse_folding/solublempnn/README.md) | `solublempnn` | Local inference | Inverse Folding | SolubleMPNN is a solubility-biased inverse-folding model trained on soluble PDB structures to design sequences with higher aqueous expression. |
| [Proton-PottsMPNN](inverse_folding/proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Standalone only | Inverse Folding | Proton-PottsMPNN is a protonation-aware PottsMPNN model that designs pH-switchable protein binders and labels titratable residue microstates. |
| [ESM-IF1](inverse_folding/esm_if1/README.md) | `esm_if1` | Local inference | Inverse Folding | ESM-IF1 is a structure-conditioned inverse-folding model that scores and samples amino-acid sequences compatible with a target 3D protein backbone. |
| [PiFold](inverse_folding/pifold/README.md) | `pifold` | Local inference | Inverse Folding | PiFold is a one-shot graph neural network that predicts backbone-conditioned amino-acid sequences in parallel in a single forward pass. |
| [unZipro](inverse_folding/unzipro/README.md) | `unzipro` | Local inference | Inverse Folding | unZipro is a structure-conditioned inverse-folding model that predicts residue amino-acid probabilities and recovery to guide protein evolution. |
| [FoldX](mutation_effects/foldx/README.md) | `foldx` | License required | Mutation Effects | FoldX is an empirical force-field suite that predicts protein stability, mutation ddG, and complex binding energetics from 3D structures. |
| [ESM-1v](mutation_effects/esm1v/README.md) | `esm1v` | Local inference | Mutation Effects | ESM-1v is a 650M-parameter protein language model that scores single-site mutation effects zero-shot using evolutionary log-likelihood ratios. |
| [ThermoMPNN](mutation_effects/thermompnn/README.md) | `thermompnn` | Local inference | Mutation Effects | ThermoMPNN is a transfer-learned graph neural network that predicts single-mutation thermodynamic stability changes (ddG) from 3D protein structures. |
| [SaProtDG](mutation_effects/saprotdg/README.md) | `saprotdg` | Local inference | Mutation Effects | SaProtDG is a structure-aware protein language model fine-tuned on mega-scale folding data to predict absolute stability (dG) and mutation ddG. |
| [RFdiffusion](protein_design/rfdiffusion/README.md) | `rfdiffusion` | Local inference | Protein Design | RFdiffusion is an SE(3) denoising diffusion model that generates de novo protein backbones for scaffolds, oligomers, and motif-conditioned designs. |
| [RFD4-Proteina](protein_design/rfd4_proteina/README.md) | `rfd4_proteina` | Catalog entry | Protein Design | RFD4-Proteina is a catalog-only protein backbone design entry with a read-only MCP catalog health helper and no executable inference API yet. |
| [BindCraft2](protein_design/bindcraft2/README.md) | `bindcraft2` | Standalone only | Protein Design | BindCraft2 is an automated binder design pipeline combining AlphaFold 2 hallucination, ProteinMPNN redesign, and refolding filters for ranked complexes. |
| [BoltzGen](protein_design/boltzgen/README.md) | `boltzgen` | Local inference | Protein Design | BoltzGen is an all-atom diffusion pipeline that designs protein, peptide, nanobody, antibody CDR, and small-molecule binders from YAML specifications. |
