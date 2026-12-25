# Solubility & Aggregation

Prediction of recombinant protein solubility and 3D aggregation propensity.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [NetSolP](netsolp/README.md) | `netsolp` | Local inference | CPU · GPU | NetSolP predicts E. coli protein solubility and structural usability probabilities from sequence using quantized distilled ESM-1b ONNX models. |
| [PLM_Sol](plm_sol/README.md) | `plm_sol` | Local inference | CPU · GPU | PLM_Sol predicts binary E. coli protein solubility from a protein sequence using frozen ProtT5-XL-UniRef50 embeddings and a BiLSTM-TextCNN classifier. |
| [ProtSolM](protsolm/README.md) | `protsolm` | Local inference | CPU · GPU | ProtSolM predicts binary protein solubility from sequence and 3D structure by fusing ESM-2 650M, ProtSSN EGNN features, and 42 biophysical descriptors. |
| [Aggrescan3D](aggrescan3d/README.md) | `aggrescan3d` | Local inference | CPU | Aggrescan3D computes structure-based residue aggregation propensity scores (A3D) from 3D PDB coordinates using FreeSASA solvent exposure and spatial smoothing. |
