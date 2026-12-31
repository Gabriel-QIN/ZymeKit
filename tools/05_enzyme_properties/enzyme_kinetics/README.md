# Enzyme Kinetics

Machine-learning prediction of kcat, Km, Ki, and catalytic efficiency.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [CatPred](catpred/README.md) | `catpred` | Local inference | CPU · GPU | Predict enzyme kinetic parameters (kcat, Km, Ki) and MVE ensemble uncertainty from protein sequence and substrate SMILES using CatPred 1.0.1, or audit an exported kcat CSV with operation='inspect_report'. |
| [UniKP](unikp/README.md) | `unikp` | Local inference | CPU · GPU | Predict enzyme kinetic parameters (kcat, Km, kcat/Km) from protein sequence and substrate SMILES using UniKP (ProtT5-XL-UniRef50 + SMILES Transformer + ExtraTreesRegressor), or audit an exported JSON report with operation='inspect_report'. |
| [CataPro](catapro/README.md) | `catapro` | Local inference | CPU · GPU | Predict enzyme kinetic parameters (kcat, Km, kcat/Km) from protein sequence and substrate SMILES using CataPro (ProtT5-XL-UniRef50 + MolT5-base + MACCS keys, 10-fold ensemble), or audit an exported JSON report with operation='inspect_report'. |
| [TurNuP](turnup/README.md) | `turnup` | Local inference | CPU · GPU | Predict enzyme turnover number (kcat, s^-1) from protein sequence and complete substrate-to-product reaction SMILES using TurNuP (ESM-1b + difference reaction fingerprint + XGBoost), or audit modeled-length coverage in an exported JSON report with operation='inspect_report'. |
