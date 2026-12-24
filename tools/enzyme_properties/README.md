# Enzyme Properties

[All modules](../README.md) · [Verification](../../TOOL_AUDIT.md) · [Environment setup](../../CONTRIBUTING.md#environments)

Review the meaning, units and experimental context of reported enzyme properties.

| Category | Typical input | Information covered |
|---|---|---|
| [Enzyme Kinetics](enzyme_kinetics/README.md) | Archived reports with units, estimates or component scores | Unit, consistency and coverage checks |
| [Substrate Specificity](substrate_specificity/README.md) | Archived scores, flags and identifiers | Coverage, duplicate and score consistency checks |
| [Optimal pH](optimal_ph/README.md) | Existing pH model exports | Agreement, normalization and completeness checks |
| [Thermostability & Optimal Temperature](thermostability_and_optimal_temperature/README.md) | Archived temperature annotations and reference measurements | Report consistency and benchmark errors |
| [Solubility & Aggregation](solubility_and_aggregation/README.md) | Existing solubility reports | Consistency of probabilities, labels and thresholds |
| [Localization & Topology](localization_and_topology/README.md) | One protein FASTA or existing feature intervals | DeepTMHMM topology or coverage and overlap in a DeepSig report |
| [Protein Disorder Prediction](protein_disorder_prediction/README.md) | Source records and license terms | Software provenance and availability |
| [Protease Cleavage Prediction](protease_cleavage_prediction/README.md) | An existing cleavage annotation report | Duplicate and conflicting records |

## Installation and verification

Each category links to the toolkit README and its source and license records. Check the audit for the exact operation tested. A source checkout, a report reader and a verified model run represent different levels of support.

[Example files](../../examples/INDEX.md) · [Input formats](../../examples/README.md) · [Local MCP service](../../README.md#local-mcp-service)
