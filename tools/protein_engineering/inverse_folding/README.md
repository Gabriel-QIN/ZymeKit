# Inverse Folding

3D backbone- and ligand-conditioned amino-acid sequence design.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ProteinMPNN](proteinmpnn/README.md) | `proteinmpnn` | Local inference | CPU · GPU | ProteinMPNN is an autoregressive graph neural network that designs foldable amino-acid sequences for monomeric and multi-chain protein backbones. |
| [LigandMPNN](ligandmpnn/README.md) | `ligandmpnn` | Local inference | CPU · GPU | LigandMPNN is an atomic-context-aware inverse-folding network that designs protein sequences conditioned on bound ligands, cofactors, and metal ions. |
| [SolubleMPNN](solublempnn/README.md) | `solublempnn` | Local inference | CPU · GPU | SolubleMPNN is a solubility-biased inverse-folding model trained on soluble PDB structures to design sequences with higher aqueous expression. |
| [Proton-PottsMPNN](proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Standalone only | CPU | Proton-PottsMPNN is a protonation-aware PottsMPNN model that designs pH-switchable protein binders and labels titratable residue microstates. |
| [ESM-IF1](esm_if1/README.md) | `esm_if1` | Local inference | CPU · GPU | ESM-IF1 is a structure-conditioned inverse-folding model that scores and samples amino-acid sequences compatible with a target 3D protein backbone. |
| [PiFold](pifold/README.md) | `pifold` | Local inference | CPU · GPU | PiFold is a one-shot graph neural network that predicts backbone-conditioned amino-acid sequences in parallel in a single forward pass. |
| [unZipro](unzipro/README.md) | `unzipro` | Local inference | CPU · GPU | unZipro is a structure-conditioned inverse-folding model that predicts residue amino-acid probabilities and recovery to guide protein evolution. |
