# Substrate Specificity

Part of **[Enzyme Properties](../README.md)**.

Even closely related enzymes can prefer very different substrates. **Substrate specificity prediction** scores enzyme–substrate pairs to match candidate catalysts to target reactions and filter false positives.

## Tools

| Tool | Key | Summary |
|---|---|---|
| [esp](esp/README.md) | `esp` | Predict enzyme-substrate compatibility probability with Alexander Kroll ESP (molecular GNN + task-specific 33-layer E... |
| [ezspecificity](ezspecificity/README.md) | `ezspecificity` | Predict pairwise enzyme-substrate specificity logits with EZSpecificity (structure_sequence EGNN + cross-attention ch... |
| [fusionesp](fusionesp/README.md) | `fusionesp` | Predict enzyme-substrate cosine similarity and binary interaction with FusionESP-1280 (ESM-2 650M + MoLFormer-XL-both... |
| [prosmith](prosmith/README.md) | `prosmith` | Predict enzyme-substrate compatibility probability with ProSmith (ESM-1b + ChemBERTa-77M-MTR + multimodal Transformer... |
