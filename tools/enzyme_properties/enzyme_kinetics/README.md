# Enzyme Kinetics

Machine-learning prediction of kcat, Km, Ki, and catalytic efficiency.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [CatPred](catpred/README.md) | `catpred` | Local inference | CPU · GPU | CatPred predicts enzyme kcat, Km, and Ki kinetic parameters with calibrated ten-member ensemble uncertainty from protein sequence and substrate SMILES. |
| [UniKP](unikp/README.md) | `unikp` | Local inference | CPU · GPU | UniKP predicts enzyme kcat, Km, and kcat/Km kinetic constants from protein sequence and substrate SMILES using ProtT5, SMILES Transformer, and ExtraTrees. |
| [CataPro](catapro/README.md) | `catapro` | Local inference | CPU · GPU | CataPro predicts enzyme kcat, Km, and kcat/Km using a 10-fold ensemble over ProtT5-XL, MolT5-base, and RDKit MACCS fingerprints from sequence and SMILES. |
| [TurNuP](turnup/README.md) | `turnup` | Local inference | CPU · GPU | TurNuP predicts enzyme turnover numbers (kcat) from sequence and full substrate-to-product reaction SMILES using ESM-1b, reaction fingerprints, and XGBoost. |
