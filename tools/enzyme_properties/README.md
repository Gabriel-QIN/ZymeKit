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

| Tool | Key | Subcategory | Description |
|---|---|---|---|
| [CatPred](enzyme_kinetics/catpred/README.md) | `catpred` | Enzyme Kinetics | CatPred is a probabilistic deep-learning framework for predicting in vitro enzyme kinetic parameters—turnover number (kcat, s⁻¹), Michaelis constant (km, mM), and... |
| [UniKP](enzyme_kinetics/unikp/README.md) | `unikp` | Enzyme Kinetics | UniKP is a unified machine-learning framework for predicting all three core enzyme kinetic constants—turnover number (kcat, s⁻¹), Michaelis constant (Km, mM), and... |
| [CataPro](enzyme_kinetics/catapro/README.md) | `catapro` | Enzyme Kinetics | CataPro is a deep-learning framework for predicting enzyme kinetic parameters directly from amino-acid sequences and substrate structures without requiring 3D crystal structures. |
| [TurNuP](enzyme_kinetics/turnup/README.md) | `turnup` | Enzyme Kinetics | TurNuP is a machine-learning predictor for enzyme turnover numbers (kcat, s⁻¹) that accounts for the entire enzymatic reaction—both substrates and products—rather... |
| [SignalP](localization_and_topology/signalp/README.md) | `signalp` | Localization & Topology | SignalP 6.0 is a leading protein language model predictor for identifying all five known types of N-terminal signal peptides (Sec/SPI, Sec/SPII, Tat/SPI, Tat/SPII,... |
| [DeepTMHMM](localization_and_topology/deeptmhmm/README.md) | `deeptmhmm` | Localization & Topology | DeepTMHMM 1.0 is a widely used deep-learning method for predicting the membrane topology of both alpha-helical and beta-barrel transmembrane proteins directly from... |
| [DeepSig](localization_and_topology/deepsig/README.md) | `deepsig` | Localization & Topology | DeepSig (v1.2.5) is a fast, CPU-only deep-learning predictor for identifying N-terminal signal peptides, transmembrane regions, and signal-peptidase cleavage sites... |
| [EpHod](optimal_ph/ephod/README.md) | `ephod` | Optimal pH | EpHod is a deep-learning method for predicting enzyme optimal catalytic pH (pHopt) directly from a single amino-acid sequence, without requiring 3D structures or experimental titration data. |
| [OpHPred](optimal_ph/ophpred/README.md) | `ophpred` | Optimal pH | OphPred (OptimalPh) is a sequence-based predictor of continuous enzyme optimal pH that combines pretrained ESM-2 protein language model embeddings with classical... |
| [OpHReda](optimal_ph/ophreda/README.md) | `ophreda` | Optimal pH | OpHReda is a retrieval-augmented deep-learning model for predicting continuous enzyme optimal pH directly from a single protein sequence. |
| [GraphEC-pH](optimal_ph/graph_ec_ph/README.md) | `graph_ec_ph` | Optimal pH | GraphEC-pH is a structure-aware geometric graph neural network that classifies enzymes into acidic (pH < 5), neutral (5 <= pH <= 9), or alkaline (pH > 9) optimum-pH regimes. |
| [ProsperousPlus](protease_cleavage_prediction/prosperousplus/README.md) | `prosperousplus` | Protease Cleavage Prediction | ProsperousPlus is a machine-learning toolkit for predicting protease-specific cleavage sites across protein sequences by integrating 110 pretrained MEROPS protease models. |
| [NetSolP](solubility_and_aggregation/netsolp/README.md) | `netsolp` | Solubility & Aggregation | NetSolP (NetSolP-D) is a fast, sequence-based deep-learning predictor of Escherichia coli protein solubility and structural usability (likelihood of being both... |
| [PLM_Sol](solubility_and_aggregation/plm_sol/README.md) | `plm_sol` | Solubility & Aggregation | PLM-Sol is a sequence-based deep-learning classifier that predicts binary E. |
| [ProtSolM](solubility_and_aggregation/protsolm/README.md) | `protsolm` | Solubility & Aggregation | ProtSolM is a multimodal, structure-aware deep-learning predictor for binary protein solubility (soluble vs insoluble). |
| [Aggrescan3D](solubility_and_aggregation/aggrescan3d/README.md) | `aggrescan3d` | Solubility & Aggregation | Aggrescan3D (A3D) is a structure-based method for predicting protein aggregation propensity from 3D coordinates, wrapped here in static mode using the Python 3 port... |
| [ESP](substrate_specificity/esp/README.md) | `esp` | Substrate Specificity | ESP (Enzyme-Substrate Prediction, Kroll et al., Nature Communications 2023) is a widely benchmarked machine-learning model that predicts whether a given enzyme will... |
| [ProSmith](substrate_specificity/prosmith/README.md) | `prosmith` | Substrate Specificity | ProSmith is a multimodal Transformer framework for predicting enzyme–substrate interaction probabilities by allowing protein residues and substrate SMILES tokens to... |
| [EZSpecificity](substrate_specificity/ezspecificity/README.md) | `ezspecificity` | Substrate Specificity | EZSpecificity is a structure-and-sequence deep-learning model for predicting pairwise enzyme–substrate specificity by explicitly modeling the 3D active-site pocket around a docked substrate. |
| [FusionESP](substrate_specificity/fusionesp/README.md) | `fusionesp` | Substrate Specificity | FusionESP (FusionESP-1280) is a contrastive multimodal framework that predicts enzyme–substrate compatibility by projecting protein sequences and small-molecule... |
| [TemStaPro](thermostability_and_optimal_temperature/temstapro/README.md) | `temstapro` | Thermostability & Optimal Temperature | TemStaPro is a protein language model framework that predicts enzyme thermostability as calibrated probabilities across nine discrete temperature thresholds from 40... |
| [Seq2Topt](thermostability_and_optimal_temperature/seq2topt/README.md) | `seq2topt` | Thermostability & Optimal Temperature | Seq2Topt is a lightweight, sequence-based deep-learning predictor of enzyme optimum catalytic temperature (Topt) and, via its companion Seq2Tm checkpoint, protein... |
| [Seq2Tm](thermostability_and_optimal_temperature/seq2tm/README.md) | `seq2tm` | Thermostability & Optimal Temperature | Seq2Tm is a lightweight, sequence-based deep-learning predictor from the Seq2Topt suite that estimates enzyme melting temperature (Tm, in °C) directly from a primary amino-acid sequence. |
