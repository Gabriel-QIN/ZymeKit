# Optimal pH

Prediction of enzyme optimum catalytic pH and pH-activity profiles.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [EpHod](ephod/README.md) | `ephod` | Local inference | CPU · GPU | Predict enzyme optimal pH from a single protein sequence using EpHod (ESM-1v + RLATtr and SVR ensemble), or reconcile an exported CSV with operation='inspect_report'. |
| [OpHPred](ophpred/README.md) | `ophpred` | Local inference | CPU · GPU | Predict enzyme optimal pH from a single protein sequence using OphPred (OptimalPh: ESM-2 650M with XGBoost, KNN, and k-mer regressors), or reconcile an exported JSON report with operation='inspect_report'. |
| [OpHReda](ophreda/README.md) | `ophreda` | Local inference | CPU · GPU | Predict enzyme optimal pH from a single protein sequence using OpHReda (ESM-2 150M + retrieved embedding augmentation), or inspect an exported retrieval report with operation='inspect_report'. |
| [GraphEC-pH](graph_ec_ph/README.md) | `graph_ec_ph` | Local inference | CPU · GPU | Classify enzyme optimum pH into acidic (<5), neutral (5-9), or alkaline (>9) using the five-fold GraphEC-pH geometric graph ensemble, or inspect an exported JSON report with operation='inspect_report'. |
