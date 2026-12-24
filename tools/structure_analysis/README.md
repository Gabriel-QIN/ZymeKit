# Structure Analysis

[All modules](../README.md) · [Verification](../../TOOL_AUDIT.md) · [Environment setup](../../CONTRIBUTING.md#environments)

Explore coordinate files, structural comparisons and geometry reports.

| Category | Typical input | Information covered |
|---|---|---|
| [Structure Prediction](structure_prediction/README.md) | Saved confidence data, paired points or fixed 5VHT inputs | Confidence summaries, point RMSD or 5VHT coordinates |
| [Structure Search & Alignment](structure_search_and_alignment/README.md) | Coordinate files or a pair of sequences | Structural alignments and pairwise similarity scores |
| [Structure Quality Assessment](structure_quality_assessment/README.md) | Protein coordinates | Geometry checks |
| [Protein Structure Analysis](protein_structure_analysis/README.md) | PDB or compatible PDBx/mmCIF coordinates | Model and atom counts, secondary structure or surface area |
| [Binding Pockets & Tunnels](binding_pockets_and_tunnels/README.md) | Coordinates or existing geometry reports | Cavity summaries and report statistics |
| [Binding Interfaces](binding_interfaces/README.md) | Existing binary labels and prediction probabilities | Classification metrics |
| [Metal-binding Sites](metal_binding_sites/README.md) | A rectangular array of scalar values and a grid spacing | CUBE text and the dimensions of the input grid |

## Installation and verification

Each category links to the toolkit README and its source and license records. Check the audit for the exact operation tested. A source checkout, a report reader and a verified model run represent different levels of support.

[Example files](../../examples/INDEX.md) · [Input formats](../../examples/README.md) · [Local MCP service](../../README.md#local-mcp-service)
