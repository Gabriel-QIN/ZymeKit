# Substrate Specificity

Enzyme-substrate compatibility and small-molecule interaction prediction.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [ESP](esp/README.md) | `esp` | Local inference | CPU · GPU | Predict enzyme-substrate compatibility probability with Alexander Kroll ESP (molecular GNN + task-specific 33-layer ESM-1b + XGBoost), or audit an exported ESP JSON report with operation='inspect_report'. |
| [ProSmith](prosmith/README.md) | `prosmith` | Local inference | CPU · GPU | Predict enzyme-substrate compatibility probability with ProSmith (ESM-1b + ChemBERTa-77M-MTR + multimodal Transformer ESP checkpoint), or audit an exported ProSmith JSON report with operation='inspect_report'. |
| [EZSpecificity](ezspecificity/README.md) | `ezspecificity` | Local inference | CPU · GPU | Predict pairwise enzyme-substrate specificity logits with EZSpecificity (structure_sequence EGNN + cross-attention checkpoint) using author-prepared docked structure, ESM, and GROVER LMDB features, or audit an exported EZSpecificity logit report with operation='inspect_report'. |
| [FusionESP](fusionesp/README.md) | `fusionesp` | Local inference | CPU · GPU | Predict enzyme-substrate cosine similarity and binary interaction with FusionESP-1280 (ESM-2 650M + MoLFormer-XL-both-10pct + contrastive projection head), or audit an exported FusionESP JSON report with operation='inspect_report'. |
