# Inverse Folding

Part of **[Protein Engineering](../README.md)**.

Inverse folding solves the reverse of structure prediction: given a fixed 3D backbone (and optionally bound ligands or metals), it designs new amino-acid sequences expected to fold into that exact geometry with improved stability or solubility.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [esm_if1](esm_if1/README.md) | `esm_if1` | Inverse-folding sequence log-likelihood scoring and backbone-conditioned sequence sampling using ESM-IF1 (esm_if1_gvp... |
| [ligandmpnn](ligandmpnn/README.md) | `ligandmpnn` | Design amino-acid sequences conditioned on a protein backbone and ligand/HETATM atomic context using LigandMPNN (v_32... |
| [pifold](pifold/README.md) | `pifold` | Predict an amino-acid sequence conditioned on a protein backbone PDB structure using PiFold (one-shot graph neural ne... |
| [proteinmpnn](proteinmpnn/README.md) | `proteinmpnn` | Design amino-acid sequences conditioned on a protein backbone PDB structure using ProteinMPNN (v_48_020). |
| [proton_pottsmpnn](proton_pottsmpnn/README.md) | `proton_pottsmpnn` | Protonation-state-aware PottsMPNN for pH-sensitive binder design and per-residue protonation labelling. |
| [solublempnn](solublempnn/README.md) | `solublempnn` | Design soluble-biased amino-acid sequences conditioned on a protein backbone PDB structure using SolubleMPNN (v_48_020). |
| [unzipro](unzipro/README.md) | `unzipro` | Predict amino-acid sequence probabilities and recovery from a protein PDB structure using unZipro. |
