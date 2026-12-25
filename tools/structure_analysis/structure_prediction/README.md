# Structure Prediction

Single-sequence and biomolecular complex 3D structure prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [AlphaFold 2](alphafold2/README.md) | `alphafold2` | Local inference | CPU · GPU | AlphaFold 2 predicts 3D monomeric and multimeric protein structures locally via ColabFold and reduces saved 50-bin pLDDT logits into confidence statistics. |
| [AlphaFold 3](alphafold3/README.md) | `alphafold3` | Local inference | CPU · GPU | AlphaFold 3 predicts all-atom 3D structures of protein, nucleic acid, ligand, and ion complexes and summarizes per-atom pLDDT confidence by band and chain. |
| [Boltz-2](boltz2/README.md) | `boltz2` | Local inference | CPU · GPU | Boltz-2 performs open-source all-atom co-folding of proteins, nucleic acids, and ligands and aggregates saved 64-bin PDE logits into distance-error metrics. |
| [ESMFold](esmfold/README.md) | `esmfold` | Local inference | CPU · GPU | ESMFold predicts single-chain protein 3D structures from sequence without MSAs and summarizes per-residue or per-atom B-factor pLDDT scores from PDB files. |
| [ESMFold2](esmfold2/README.md) | `esmfold2` | Local inference | CPU · GPU | ESMFold2 reduces saved 50-bin atom-level pLDDT logits into masked atom and token confidence means, with local sequence folding available in Python. |
| [RoseTTAFold3](rosettafold3/README.md) | `rosettafold3` | Local inference | CPU · GPU | RoseTTAFold3 is an all-atom biomolecular structure predictor, wrapped here to verify local RF3 assets and run the fixed 5VHT dimer benchmark on CPU or CUDA. |
| [OpenDDE](opendde/README.md) | `opendde` | Local inference | CPU · GPU | OpenDDE predicts Apache-2.0 licensed all-atom biomolecular structures from sequence using Pairformer diffusion and inspects local checkpoint manifests. |
