# Protein Engineering

Inverse folding, mutation stability effects, disulfide engineering, and de novo protein design. Contains **19 tools** across **4 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Disulfide Engineering](disulfide_engineering/README.md) | 1 | Rational engineered disulfide bond pair scanning based on C-beta geometry and chi3 energetics. |
| [Inverse Folding](inverse_folding/README.md) | 7 | 3D backbone- and ligand-conditioned amino-acid sequence design. |
| [Mutation Effects](mutation_effects/README.md) | 6 | Zero-shot fitness scoring, evolutionary epistasis, and mutation stability change (ddG) prediction. |
| [Protein Design](protein_design/README.md) | 5 | De novo generative backbone, catalytic-motif scaffolding, and binder design workflows. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [Disulfide by Design 2](disulfide_engineering/disulfide_by_design/README.md) | `disulfide_by_design` | Local inference | Disulfide Engineering | Scan a 3D protein structure (PDB or mmCIF) for candidate engineered disulfide bond residue pairs using Disulfide by Design 2 (DbD2) C-beta geometry, tetrahedral S-gamma rotamer placement, chi3 dihedral energy, and B-factor ranking. |
| [ProteinMPNN](inverse_folding/proteinmpnn/README.md) | `proteinmpnn` | Local inference | Inverse Folding | Design amino-acid sequences conditioned on a protein backbone PDB structure using ProteinMPNN (v_48_020). |
| [LigandMPNN](inverse_folding/ligandmpnn/README.md) | `ligandmpnn` | Local inference | Inverse Folding | Design amino-acid sequences conditioned on a protein backbone and ligand/HETATM atomic context using LigandMPNN (v_32_010_25). |
| [SolubleMPNN](inverse_folding/solublempnn/README.md) | `solublempnn` | Local inference | Inverse Folding | Design soluble-biased amino-acid sequences conditioned on a protein backbone PDB structure using SolubleMPNN (v_48_020). |
| [Proton-PottsMPNN](inverse_folding/proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Local inference | Inverse Folding | Protonation-state-aware PottsMPNN for pH-sensitive binder design and per-residue protonation labelling. |
| [ESM-IF1](inverse_folding/esm_if1/README.md) | `esm_if1` | Local inference | Inverse Folding | Inverse-folding sequence log-likelihood scoring and backbone-conditioned sequence sampling using ESM-IF1 (esm_if1_gvp4_t16_142M_UR50). |
| [PiFold](inverse_folding/pifold/README.md) | `pifold` | Local inference | Inverse Folding | Predict an amino-acid sequence conditioned on a protein backbone PDB structure using PiFold (one-shot graph neural network inverse folding). |
| [unZipro](inverse_folding/unzipro/README.md) | `unzipro` | Local inference | Inverse Folding | Predict amino-acid sequence probabilities and recovery from a protein PDB structure using unZipro. |
| [FoldX](mutation_effects/foldx/README.md) | `foldx` | License required | Mutation Effects | Compute protein mutation ddG, repair structures, evaluate stability, and analyze complexes using the FoldX empirical force field. |
| [ESM-1v](mutation_effects/esm1v/README.md) | `esm1v` | Local inference | Mutation Effects | Score single-site protein mutations using ESM-1v (esm1v_t33_650M_UR90S_1) zero-shot log-likelihood ratios. |
| [ThermoMPNN](mutation_effects/thermompnn/README.md) | `thermompnn` | Local inference | Mutation Effects | Single-mutation thermodynamic stability change (ddG, kcal/mol) prediction using ThermoMPNN (thermoMPNN_default.pt). |
| [SaProtDG](mutation_effects/saprotdg/README.md) | `saprotdg` | Local inference | Mutation Effects | Predict single-site mutation ΔΔG (ΔG_mutant - ΔG_wild_type) using SaProt-ddG with sequence-only masked structure tokens ('#'). |
| [ProSST](mutation_effects/prosst/README.md) | `prosst` | Local inference | Mutation Effects | Structure-aware zero-shot mutation effect scoring using AI4Protein/ProSST-20 with 3D structure quantization. |
| [GEMME](mutation_effects/gemme/README.md) | `gemme` | Local inference | Mutation Effects | Predict single-site and combinatorial protein mutational effects using GEMME (JET2 evolutionary trace and global epistasis). |
| [RFdiffusion](protein_design/rfdiffusion/README.md) | `rfdiffusion` | Local inference | Protein Design | Generate de novo protein backbones using RFdiffusion (scripts/run_inference.py with Base_ckpt.pt) inside an isolated temporary directory. |
| [RFD4-Proteina](protein_design/rfd4_proteina/README.md) | `rfd4_proteina` | Catalog entry | Protein Design | All-atom biomolecular structure design (monomers, motif scaffolding, and ligand/protein binders) using RFD4-Proteina flow matching. |
| [BindCraft2](protein_design/bindcraft2/README.md) | `bindcraft2` | Local inference | Protein Design | De novo protein, peptide, and scaffolded binder design using BindCraft2 (AlphaFold2 gradient hallucination + ProteinMPNN redesign + AF2 refolding). |
| [BoltzGen](protein_design/boltzgen/README.md) | `boltzgen` | Local inference | Protein Design | Standalone API contract for BoltzGen universal binder design (protein, peptide, nanobody, and small-molecule binders). |
| [Riff-Diff](protein_design/riff_diff/README.md) | `riff_diff` | Local inference | Protein Design | Prepare catalytic inverse-rotamer motif assemblies, Rosetta ligand params, and RFdiffusion scaffold contigs using Riff-Diff. |
