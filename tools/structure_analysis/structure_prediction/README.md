# Structure Prediction

Single-sequence and biomolecular complex 3D structure prediction.

| Tool | Key | Description |
|---|---|---|
| [AlphaFold 2](alphafold2/README.md) | `alphafold2` | Predicts monomeric and multimeric protein 3D structures locally via ColabFold (colabfoldbatch) or reduces saved predicted-LDDT (pLDDT) logits. |
| [AlphaFold 3](alphafold3/README.md) | `alphafold3` | Predicts all-atom biomolecular complex structures (proteins, nucleic acids, ligands, ions) with AlphaFold 3 or summarizes per-atom pLDDT confidence categories. |
| [Boltz-2](boltz2/README.md) | `boltz2` | Runs open-source Boltz-2 biomolecular structure prediction (proteins, nucleic acids, ligands) or aggregates saved Predicted Distance Error (PDE) logits. |
| [ESMFold](esmfold/README.md) | `esmfold` | ESMFold v1 is an ultra-fast, single-sequence protein structure predictor that generates 3D atomic coordinates directly from a primary amino-acid sequence without... |
| [ESMFold2](esmfold2/README.md) | `esmfold2` | Reduces saved ESMFold2 50-bin atom-level pLDDT confidence logits to atom- and token-level means using the ESM SDK. |
| [RoseTTAFold3](rosettafold3/README.md) | `rosettafold3` | RoseTTAFold3 (RF3, from RosettaCommons Foundry) is an open-source all-atom biomolecular structure prediction model built on AtomWorks tokenization and diffusion-based coordinate generation. |
| [OpenDDE](opendde/README.md) | `opendde` | Predicts all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, openddev1) or inspects the local model manifest. |
