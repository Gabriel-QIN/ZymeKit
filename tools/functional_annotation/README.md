# Functional Annotation

[All modules](../README.md) · [Verification](../../TOOL_AUDIT.md) · [Environment setup](../../CONTRIBUTING.md#environments)

Look up curated records, map reaction atoms, compute fingerprints, classify reactions and cofactors, and check annotation files.

| Category | Typical input | Information covered |
|---|---|---|
| [Protein Family Classification](protein_family_classification/README.md) | Family accessions, structure IDs or exported annotations | Family metadata and match summaries |
| [Cofactor Prediction & Annotation](cofactor_prediction_and_annotation/README.md) | A supplied sequence, an accession or an existing report | Whole-record cofactor decisions, header fields or report counts |
| [Function & EC Prediction](function_and_ec_prediction/README.md) | Existing reports, traces or manifests | Format checks and annotation coverage |
| [Reaction Informatics](reaction_informatics/README.md) | Molecular or reaction SMILES, SDF records or reaction IDs | Molecular descriptors, mappings, fingerprints, reaction class scores or cross-references |
| [Catalytic Site Annotation](catalytic_site_annotation/README.md) | A PDB file or an M-CSA identifier | EnzyMM report counts and M-CSA to EC cross-references |
| [Catalytic Mechanism](catalytic_mechanism/README.md) | EC numbers or source-specific reaction identifiers | Reaction names, classification and reference counts |

## Installation and verification

Each category links to the toolkit README and its source and license records. Check the audit for the exact operation tested. A source checkout, a report reader and a verified model run represent different levels of support.

[Example files](../../examples/INDEX.md) · [Input formats](../../examples/README.md) · [Local MCP service](../../README.md#local-mcp-service)
