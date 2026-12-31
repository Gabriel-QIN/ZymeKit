# Domain Segmentation

Deep-learning 3D structural domain segmentation into catalytic cores, linkers, and accessory domains.

| Tool | Key | Capability | Devices | Description |
|---|---|---|---|---|
| [Merizo](merizo/README.md) | `merizo` | Local inference | CPU · GPU | Segment 3D protein structures into structural domains using Merizo (Invariant Point Attention) and return domain boundaries, residue ranges, per-domain lengths, and pIoU confidence. |
| [Chainsaw](chainsaw/README.md) | `chainsaw` | Local inference | CPU · GPU | Predict protein structural domain boundaries and confidence scores from PDB or mmCIF structures using Chainsaw (fully convolutional neural network over distance and secondary-structure matrices). |
