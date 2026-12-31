# Structure Prediction

Single-sequence and biomolecular complex 3D structure prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [AlphaFold 2](alphafold2/README.md) | `alphafold2` | Local inference | CPU · GPU | Predict protein structures locally with ColabFold / AlphaFold 2 (colabfold_batch), or summarize saved predicted-LDDT logits. |
| [AlphaFold 3](alphafold3/README.md) | `alphafold3` | Local inference | CPU · GPU | Predict biomolecular structures with AlphaFold 3 (operation='predict') or group existing atom confidence values by official category and chain (operation='confidence'). |
| [Boltz-2](boltz2/README.md) | `boltz2` | Local inference | CPU · GPU | Run Boltz-2 biomolecular structure prediction or aggregate saved PDE logits. |
| [ESMFold](esmfold/README.md) | `esmfold` | Local inference | CPU · GPU | Predict single-chain protein 3D structure from an amino-acid sequence using ESMFold v1 (Meta AI / Hugging Face), or summarize B-factor pLDDT values from an existing PDB file with operation='summarize_confidence'. |
| [ESMFold2](esmfold2/README.md) | `esmfold2` | Local inference | CPU · GPU | Reduce saved ESMFold2 confidence logits by atom and token with the installed SDK. |
| [RoseTTAFold3](rosettafold3/README.md) | `rosettafold3` | Local inference | CPU · GPU | Verify RF3 assets by default or predict the fixed 5VHT dimer in single or batch mode on CPU or CUDA. |
| [OpenDDE](opendde/README.md) | `opendde` | Local inference | CPU · GPU | Predict all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, opendde_v1). |
