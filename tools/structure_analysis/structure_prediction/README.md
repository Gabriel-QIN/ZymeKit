# Structure Prediction

Part of **[Structure Analysis](../README.md)**.

Predicting atomic 3D structures directly from amino-acid sequences (and optionally ligands or nucleic acids) bridges the gap between genomic sequencing and structural biology. Modern deep learning models generate monomer and complex models with per-residue confidence (pLDDT, pTM, ipTM).

## Tools

| Tool | Key | Summary |
|---|---|---|
| [alphafold2](alphafold2/README.md) | `alphafold2` | Predict protein structures locally with ColabFold / AlphaFold 2 (colabfold_batch), or summarize saved predicted-LDDT ... |
| [alphafold3](alphafold3/README.md) | `alphafold3` | Predict biomolecular structures with AlphaFold 3 (operation='predict') or group existing atom confidence values by of... |
| [boltz2](boltz2/README.md) | `boltz2` | Run Boltz-2 biomolecular structure prediction or aggregate saved PDE logits. |
| [esmfold](esmfold/README.md) | `esmfold` | Predict single-chain protein 3D structure from an amino-acid sequence using ESMFold v1 (Meta AI / Hugging Face), or s... |
| [esmfold2](esmfold2/README.md) | `esmfold2` | Reduce saved ESMFold2 confidence logits by atom and token with the installed SDK. |
| [opendde](opendde/README.md) | `opendde` | Predict all-atom biomolecular structures with OpenDDE v1.2.0 (Apache-2.0, opendde_v1). |
| [rosettafold3](rosettafold3/README.md) | `rosettafold3` | Verify RF3 assets by default or predict the fixed 5VHT dimer in single or batch mode on CPU or CUDA. |
