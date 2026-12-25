# Inverse Folding

3D backbone- and ligand-conditioned amino-acid sequence design.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ProteinMPNN](proteinmpnn/README.md) | `proteinmpnn` | Local inference | CPU · GPU | Design amino-acid sequences conditioned on a protein backbone PDB structure using ProteinMPNN (v_48_020). |
| [LigandMPNN](ligandmpnn/README.md) | `ligandmpnn` | Local inference | CPU · GPU | Design amino-acid sequences conditioned on a protein backbone and ligand/HETATM atomic context using LigandMPNN (v_32_010_25). |
| [SolubleMPNN](solublempnn/README.md) | `solublempnn` | Local inference | CPU · GPU | Design soluble-biased amino-acid sequences conditioned on a protein backbone PDB structure using SolubleMPNN (v_48_020). |
| [Proton-PottsMPNN](proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Local inference | CPU | Protonation-state-aware PottsMPNN for pH-sensitive binder design and per-residue protonation labelling. |
| [ESM-IF1](esm_if1/README.md) | `esm_if1` | Local inference | CPU · GPU | Inverse-folding sequence log-likelihood scoring and backbone-conditioned sequence sampling using ESM-IF1 (esm_if1_gvp4_t16_142M_UR50). |
| [PiFold](pifold/README.md) | `pifold` | Local inference | CPU · GPU | Predict an amino-acid sequence conditioned on a protein backbone PDB structure using PiFold (one-shot graph neural network inverse folding). |
| [unZipro](unzipro/README.md) | `unzipro` | Local inference | CPU · GPU | Predict amino-acid sequence probabilities and recovery from a protein PDB structure using unZipro. |
