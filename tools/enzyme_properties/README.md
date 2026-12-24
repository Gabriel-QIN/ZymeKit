# Enzyme Properties

Prediction of enzyme kinetics, optimal pH/temperature, thermostability, solubility, aggregation, cleavage, and localization.

## Categories

| Category | Tools | Description |
|---|---:|---|
| [Enzyme Kinetics](enzyme_kinetics/README.md) | 4 | Predict enzyme kinetic parameters (kcat, Km, kcat/Km) from protein sequence and substrate SMILES using CataPro (ProtT5-XL-UniRef50 + MolT5-base + MACCS keys, 10-fold ensemble), or audit an exported JSON report with operation='inspect_report' |
| [Localization And Topology](localization_and_topology/README.md) | 3 | Predict signal peptides and cleavage sites from a single protein sequence using DeepSig v1 |
| [Optimal Ph](optimal_ph/README.md) | 4 | Predict enzyme optimal pH from a single protein sequence using EpHod (ESM-1v + RLATtr and SVR ensemble), or reconcile an exported CSV with operation='inspect_report' |
| [Protease Cleavage Prediction](protease_cleavage_prediction/README.md) | 1 | Predict protease cleavage sites from a single protein sequence using pretrained ProsperousPlus models (CPU-only PyCaret/scikit-learn/AODE), or detect duplicate/conflicting rows in an exported results |
| [Protein Disorder Prediction](protein_disorder_prediction/README.md) | 0 | — |
| [Solubility And Aggregation](solubility_and_aggregation/README.md) | 4 | Compute structure-based protein aggregation propensity scores (A3D) in static mode using the Python 3 port of Aggrescan3D (aggrescan3d_py3) and bundled FreeSASA |
| [Substrate Specificity](substrate_specificity/README.md) | 4 | Predict enzyme-substrate compatibility probability with Alexander Kroll ESP (molecular GNN + task-specific 33-layer ESM-1b + XGBoost), or audit an exported ESP JSON report with operation='inspect_report' |
| [Thermostability And Optimal Temperature](thermostability_and_optimal_temperature/README.md) | 4 | Predict enzyme melting temperature (Tm, in degrees Celsius) from a single protein sequence using standalone Seq2Tm (ESM-2 8M + MultiAttModel), or inspect an archived CSV report with operation='inspect_report' |
