# Protein Engineering

Inverse folding, mutation stability effects, and de novo protein design. Contains **15 tools** across **3 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Inverse Folding](inverse_folding/README.md) | 7 | 3D backbone- and ligand-conditioned amino-acid sequence design. |
| [Mutation Effects](mutation_effects/README.md) | 4 | Zero-shot fitness scoring and mutation-induced stability change (ΔΔG) prediction. |
| [Protein Design](protein_design/README.md) | 4 | De novo generative backbone and binder design workflows. |

## Tools

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [ProteinMPNN](inverse_folding/proteinmpnn/README.md) | `proteinmpnn` | Inverse Folding | ProteinMPNN is a widely adopted deep-learning inverse-folding method that designs robust, foldable amino-acid sequences for arbitrary 3D protein backbones,... |
| [LigandMPNN](inverse_folding/ligandmpnn/README.md) | `ligandmpnn` | Inverse Folding | LigandMPNN is an atomic-context-aware inverse-folding neural network that designs protein sequences explicitly around bound small-molecule ligands, cofactors, nucleotides, and metal ions. |
| [SolubleMPNN](inverse_folding/solublempnn/README.md) | `solublempnn` | Inverse Folding | Solubility-biased ProteinMPNN variant trained on soluble PDB structures to improve recombinant expression and solubility (dauparas/ProteinMPNN). |
| [Proton-PottsMPNN](inverse_folding/proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Inverse Folding | Proton-PottsMPNN extends energy-based PottsMPNN inverse folding with explicit protonation-state modeling to design pH-switchable protein binders and annotate... |
| [ESM-IF1](inverse_folding/esm_if1/README.md) | `esm_if1` | Inverse Folding | ESM-IF1 is a structure-conditioned inverse-folding model trained on millions of AlphaFold2-predicted protein structures from UniRef50, designed to score and... |
| [PiFold](inverse_folding/pifold/README.md) | `pifold` | Inverse Folding | Fast one-shot graph neural network for backbone-conditioned protein inverse folding (A4Bio/PiFold). |
| [unZipro](inverse_folding/unzipro/README.md) | `unzipro` | Inverse Folding | Structure-conditioned inverse-folding model predicting amino-acid sequence probabilities and recovery from a protein PDB structure. |
| [FoldX](mutation_effects/foldx/README.md) | `foldx` | Mutation Effects | FoldX is an established empirical force-field suite for quantifying protein thermodynamic stability, mutation-induced folding free-energy changes (ΔΔG), and... |
| [ESM-1v](mutation_effects/esm1v/README.md) | `esm1v` | Mutation Effects | Zero-shot protein language model (esm1vt33650MUR90S1) for scoring single-site mutation effects via log-likelihood ratios (facebookresearch/esm). |
| [ThermoMPNN](mutation_effects/thermompnn/README.md) | `thermompnn` | Mutation Effects | ThermoMPNN is a transfer-learned graph neural network built on ProteinMPNN that predicts single-mutation thermodynamic stability changes (ΔΔG, in kcal/mol) directly... |
| [SaProtDG](mutation_effects/saprotdg/README.md) | `saprotdg` | Mutation Effects | Structure-aware protein language model wrapper predicting single-site mutation thermodynamic stability changes (ΔΔG). |
| [RFdiffusion](protein_design/rfdiffusion/README.md) | `rfdiffusion` | Protein Design | Denoising diffusion probabilistic model on SE(3) for de novo protein backbone design (RosettaCommons/RFdiffusion). |
| [RFD4-Proteina](protein_design/rfd4_proteina/README.md) | `rfd4_proteina` | Protein Design | RFD4-Proteina is a generative protein backbone design entry in the ZymeKit protein engineering catalog, targeting de novo scaffold generation and motif-conditioned... |
| [BindCraft2](protein_design/bindcraft2/README.md) | `bindcraft2` | Protein Design | Standalone wrapper for BindCraft2 (https://github.com/PacesaLab/BindCraft2, v1.0.4), a unified de novo protein, peptide, and scaffolded binder design pipeline built... |
| [BoltzGen](protein_design/boltzgen/README.md) | `boltzgen` | Protein Design | BoltzGen is an all-atom generative diffusion pipeline for designing de novo protein, peptide, nanobody, antibody CDR, and small-molecule binders directly from a... |
