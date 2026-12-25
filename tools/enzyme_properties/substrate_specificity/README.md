# Substrate Specificity

Enzyme–substrate compatibility and small-molecule interaction prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ESP](esp/README.md) | `esp` | Local inference | CPU · GPU | ESP predicts enzyme-substrate compatibility probabilities from protein sequence and substrate structure using a molecular GNN, fine-tuned ESM-1b, and XGBoost. |
| [ProSmith](prosmith/README.md) | `prosmith` | Local inference | CPU · GPU | ProSmith predicts enzyme-substrate compatibility probabilities via token-level cross-attention over ESM-1b protein and ChemBERTa-77M-MTR SMILES embeddings. |
| [EZSpecificity](ezspecificity/README.md) | `ezspecificity` | Local inference | CPU · GPU | EZSpecificity predicts enzyme-substrate specificity logits using a 3-layer equivariant GNN and cross-attention over docked pocket, ESM, and GROVER features. |
| [FusionESP](fusionesp/README.md) | `fusionesp` | Local inference | CPU · GPU | FusionESP predicts enzyme-substrate cosine similarity and binary compatibility using ESM-2 650M, MoLFormer-XL, and a contrastive projection head. |
