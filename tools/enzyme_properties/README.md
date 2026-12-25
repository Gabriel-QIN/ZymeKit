# Enzyme Properties

Kinetics, substrate specificity, optimal pH, thermostability, solubility, and localization. Contains **23 tools** across **7 subcategories**.

| Subcategory | Tools | Description |
|---|---:|---|
| [Enzyme Kinetics](enzyme_kinetics/README.md) | 4 | Machine-learning prediction of kcat, Km, Ki, and catalytic efficiency. |
| [Localization & Topology](localization_and_topology/README.md) | 3 | Signal peptide detection and transmembrane topology prediction. |
| [Optimal pH](optimal_ph/README.md) | 4 | Prediction of enzyme optimum catalytic pH and pH-activity profiles. |
| [Protease Cleavage Prediction](protease_cleavage_prediction/README.md) | 1 | Prediction of protease-specific substrate cleavage sites. |
| [Solubility & Aggregation](solubility_and_aggregation/README.md) | 4 | Prediction of recombinant protein solubility and 3D aggregation propensity. |
| [Substrate Specificity](substrate_specificity/README.md) | 4 | Enzyme–substrate compatibility and small-molecule interaction prediction. |
| [Thermostability & Optimal Temperature](thermostability_and_optimal_temperature/README.md) | 3 | Prediction of melting temperature (Tm), optimum temperature (Topt), and thermostability. |

## Tools

| Tool | Key | Capability | Subcategory | Description |
|---|---|---|---|---|
| [CatPred](enzyme_kinetics/catpred/README.md) | `catpred` | Local inference | Enzyme Kinetics | CatPred predicts enzyme kcat, Km, and Ki kinetic parameters with calibrated ten-member ensemble uncertainty from protein sequence and substrate SMILES. |
| [UniKP](enzyme_kinetics/unikp/README.md) | `unikp` | Local inference | Enzyme Kinetics | UniKP predicts enzyme kcat, Km, and kcat/Km kinetic constants from protein sequence and substrate SMILES using ProtT5, SMILES Transformer, and ExtraTrees. |
| [CataPro](enzyme_kinetics/catapro/README.md) | `catapro` | Local inference | Enzyme Kinetics | CataPro predicts enzyme kcat, Km, and kcat/Km using a 10-fold ensemble over ProtT5-XL, MolT5-base, and RDKit MACCS fingerprints from sequence and SMILES. |
| [TurNuP](enzyme_kinetics/turnup/README.md) | `turnup` | Local inference | Enzyme Kinetics | TurNuP predicts enzyme turnover numbers (kcat) from sequence and full substrate-to-product reaction SMILES using ESM-1b, reaction fingerprints, and XGBoost. |
| [SignalP](localization_and_topology/signalp/README.md) | `signalp` | License required | Localization & Topology | SignalP 6.0 predicts all five N-terminal signal peptide types and cleavage sites; this wrapper returns a BACKEND_UNAVAILABLE status with DTU web links. |
| [DeepTMHMM](localization_and_topology/deeptmhmm/README.md) | `deeptmhmm` | Local inference | Localization & Topology | DeepTMHMM predicts per-residue alpha-helical and beta-barrel membrane topology and signal peptides from FASTA using ESM-1b and a five-fold CRF ensemble. |
| [DeepSig](localization_and_topology/deepsig/README.md) | `deepsig` | Local inference | Localization & Topology | DeepSig predicts N-terminal signal peptides, transmembrane regions, and cleavage sites on CPU using organism-specific 20-CNN and 20-CRF ensembles. |
| [EpHod](optimal_ph/ephod/README.md) | `ephod` | Local inference | Optimal pH | EpHod predicts enzyme optimal catalytic pH from a protein sequence using ESM-1v embeddings with a Residual Light Attention and SVR ensemble. |
| [OpHPred](optimal_ph/ophpred/README.md) | `ophpred` | Local inference | Optimal pH | OpHPred predicts continuous enzyme optimal pH from sequence using ESM-2 650M embeddings scored by XGBoost, KNN, and k-mer regressors. |
| [OpHReda](optimal_ph/ophreda/README.md) | `ophreda` | Local inference | Optimal pH | OpHReda predicts continuous enzyme optimal pH from sequence by pairing ESM-2 150M embeddings with top-3 cosine neighbor retrieval and Transformer calibration. |
| [GraphEC-pH](optimal_ph/graph_ec_ph/README.md) | `graph_ec_ph` | Local inference | Optimal pH | GraphEC-pH classifies enzyme optimum pH into acidic, neutral, or alkaline regimes using a five-fold geometric graph ensemble over ESMFold, ProtT5, and DSSP. |
| [ProsperousPlus](protease_cleavage_prediction/prosperousplus/README.md) | `prosperousplus` | Local inference | Protease Cleavage Prediction | ProsperousPlus predicts protease-specific cleavage sites from a protein sequence using 110 pretrained MEROPS AutoML models over 8-mer P4–P4' windows. |
| [NetSolP](solubility_and_aggregation/netsolp/README.md) | `netsolp` | Local inference | Solubility & Aggregation | NetSolP predicts E. coli protein solubility and structural usability probabilities from sequence using quantized distilled ESM-1b ONNX models. |
| [PLM_Sol](solubility_and_aggregation/plm_sol/README.md) | `plm_sol` | Local inference | Solubility & Aggregation | PLM_Sol predicts binary E. coli protein solubility from a protein sequence using frozen ProtT5-XL-UniRef50 embeddings and a BiLSTM-TextCNN classifier. |
| [ProtSolM](solubility_and_aggregation/protsolm/README.md) | `protsolm` | Local inference | Solubility & Aggregation | ProtSolM predicts binary protein solubility from sequence and 3D structure by fusing ESM-2 650M, ProtSSN EGNN features, and 42 biophysical descriptors. |
| [Aggrescan3D](solubility_and_aggregation/aggrescan3d/README.md) | `aggrescan3d` | Local inference | Solubility & Aggregation | Aggrescan3D computes structure-based residue aggregation propensity scores (A3D) from 3D PDB coordinates using FreeSASA solvent exposure and spatial smoothing. |
| [ESP](substrate_specificity/esp/README.md) | `esp` | Local inference | Substrate Specificity | ESP predicts enzyme-substrate compatibility probabilities from protein sequence and substrate structure using a molecular GNN, fine-tuned ESM-1b, and XGBoost. |
| [ProSmith](substrate_specificity/prosmith/README.md) | `prosmith` | Local inference | Substrate Specificity | ProSmith predicts enzyme-substrate compatibility probabilities via token-level cross-attention over ESM-1b protein and ChemBERTa-77M-MTR SMILES embeddings. |
| [EZSpecificity](substrate_specificity/ezspecificity/README.md) | `ezspecificity` | Local inference | Substrate Specificity | EZSpecificity predicts enzyme-substrate specificity logits using a 3-layer equivariant GNN and cross-attention over docked pocket, ESM, and GROVER features. |
| [FusionESP](substrate_specificity/fusionesp/README.md) | `fusionesp` | Local inference | Substrate Specificity | FusionESP predicts enzyme-substrate cosine similarity and binary compatibility using ESM-2 650M, MoLFormer-XL, and a contrastive projection head. |
| [TemStaPro](thermostability_and_optimal_temperature/temstapro/README.md) | `temstapro` | Local inference | Thermostability & Optimal Temperature | TemStaPro predicts protein thermostability probabilities across nine thresholds (40–80 °C) using ProtT5-XL embeddings and 45 ensemble MLP classifiers. |
| [Seq2Topt](thermostability_and_optimal_temperature/seq2topt/README.md) | `seq2topt` | Local inference | Thermostability & Optimal Temperature | Seq2Topt predicts enzyme optimum catalytic temperature (Topt) or melting temperature (Tm) in °C from sequence using ESM-2 8M and a multi-attention residual CNN. |
| [Seq2Tm](thermostability_and_optimal_temperature/seq2tm/README.md) | `seq2tm` | Local inference | Thermostability & Optimal Temperature | Seq2Tm predicts protein melting temperature (Tm, °C) from a single sequence using ESM-2 8M embeddings and MultiAttModel, and audits archived Tm CSV reports. |
