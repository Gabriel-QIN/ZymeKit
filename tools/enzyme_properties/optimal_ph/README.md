# Optimal pH

Prediction of enzyme optimum catalytic pH and pH-activity profiles.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [EpHod](ephod/README.md) | `ephod` | Local inference | CPU · GPU | EpHod predicts enzyme optimal catalytic pH from a protein sequence using ESM-1v embeddings with a Residual Light Attention and SVR ensemble. |
| [OpHPred](ophpred/README.md) | `ophpred` | Local inference | CPU · GPU | OpHPred predicts continuous enzyme optimal pH from sequence using ESM-2 650M embeddings scored by XGBoost, KNN, and k-mer regressors. |
| [OpHReda](ophreda/README.md) | `ophreda` | Local inference | CPU · GPU | OpHReda predicts continuous enzyme optimal pH from sequence by pairing ESM-2 150M embeddings with top-3 cosine neighbor retrieval and Transformer calibration. |
| [GraphEC-pH](graph_ec_ph/README.md) | `graph_ec_ph` | Local inference | CPU · GPU | GraphEC-pH classifies enzyme optimum pH into acidic, neutral, or alkaline regimes using a five-fold geometric graph ensemble over ESMFold, ProtT5, and DSSP. |
